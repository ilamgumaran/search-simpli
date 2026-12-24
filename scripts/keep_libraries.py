#!/usr/bin/env python3
"""S9-T4: the last six macOS libraries, kept outside the repository and tried.

Usage (from a checkout with the whole history, on macOS arm64):

    python3 scripts/keep_libraries.py FOLDER              # keep, write, compare
    python3 scripts/keep_libraries.py FOLDER --keep-only  # keep the six only
    python3 scripts/keep_libraries.py --write-list NEW    # the list, from history

FOLDER is a folder outside the repository, in no git working tree. The six are the package numbers of
`NUMBERS`, each the library of the newest commit of `--ref` (default `HEAD`)
that changed it while the pubspec said that number. Their commits, digests,
lengths and `ss_version` answers stand in tests/fixtures/kept-libraries.json,
and a kept file that is a link or not the list's is refused. It is read and
checked again before it is loaded; a file exchanged after its check, while the
tool runs, is not found: the folder is the user's own. Nothing is written over:
a library, the corpus or an index folder already there is left as it is, and an
index folder already there is taken on the presence of its `MANIFEST`.

Then one small corpus of invented words, made from a seed, is written into an
index folder by each library through its own `ss_index_folder`, with and
without file-name sections. Every older library answers a fixed list of
questions over its own two folders; today's library (the checkout's) answers
the same over all of them; whole answers are compared. One library to a
process, always.

Exit status: 0 every answer the same; 1 an answer differs; 2 refused or could
not run.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = "bindings/dart/search_simpli/native/macos-arm64/libsearch_simpli.dylib"
PUBSPEC = "bindings/dart/search_simpli/pubspec.yaml"
LIST = ROOT / "tests" / "fixtures" / "kept-libraries.json"
NUMBERS = tuple(f"0.13.{n}" for n in range(19, 25))
VARIANTS = ("names", "plain")  # with and without file-name sections
SEED = 9405
MTIME = 1_750_000_000  # every corpus file's, so that two machines answer alike


class Refused(Exception):
    """Something is not what it must be. Nothing was written over."""


# ------------------------------------------------------------------ history --


def git(*args: str) -> bytes:
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)
    if done.returncode != 0:
        raise Refused(f"git {' '.join(args)}: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def package_at(commit: str) -> str:
    found = re.search(rb"(?m)^version:\s*(\S+)", git("show", f"{commit}:{PUBSPEC}"))
    return found.group(1).decode() if found else ""


def find_in_history(ref: str = "HEAD", numbers: tuple[str, ...] = NUMBERS) -> dict[str, str]:
    """{number: commit}. "Last": the newest commit (topological order) that
    changed the library while the pubspec said the number. Cross-checked: the
    library of the last first-parent commit with that number is the same."""
    found: dict[str, str] = {}
    for commit in git("log", "--topo-order", "--format=%H", ref, "--", LIBRARY).decode().split():
        number = package_at(commit)
        if number in numbers and number not in found:
            found[number] = commit
        if len(found) == len(numbers):
            break
    missing = [n for n in numbers if n not in found]
    if missing:
        raise Refused(f"no library in the history of {ref} for {', '.join(missing)}")
    standing: dict[str, str] = {}
    for commit in git("log", "--first-parent", "--format=%H", ref).decode().split():
        standing.setdefault(package_at(commit), commit)
        if all(n in standing for n in numbers):
            break
    for number in numbers:
        if number not in standing:
            raise Refused(f"{number} never stood on the first-parent line of {ref}")
        if git("rev-parse", f"{standing[number]}:{LIBRARY}") != git("rev-parse", f"{found[number]}:{LIBRARY}"):
            raise Refused(f"{number}: the last build is not the library that stood last under this number")
    return found


def library_at(commit: str) -> bytes:
    return git("show", f"{commit}:{LIBRARY}")


# ---------------------------------------------------------------- keeping ----


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_list(path: Path = LIST) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["libraries"]


def kept_path(folder: Path, number: str) -> Path:
    return folder / f"libsearch_simpli-{number}.dylib"


def check_file(folder: Path, entry: dict) -> None:
    """Reads one kept library; refuses a link and anything not the list's."""
    path = kept_path(folder, entry["package"])
    if path.is_symlink():
        raise Refused(f"the kept library of {entry['package']} is a link; left as it is")
    data = path.read_bytes()
    if len(data) != entry["bytes"] or sha256(data) != entry["sha256"]:
        raise Refused(f"the kept library of {entry['package']} is not the list's (digest or length); left as it is")


def check_kept(folder: Path, entries: list[dict]) -> None:
    """Every kept file already there, checked before anything is written."""
    for entry in entries:
        if os.path.lexists(kept_path(folder, entry["package"])):
            check_file(folder, entry)


def child(*args: str) -> str:
    """This script again, in a process that loads one library."""
    done = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), *args], capture_output=True, timeout=300)
    if done.returncode != 0:
        lines = done.stderr.decode(errors="replace").strip().splitlines()
        raise Refused(f"{args[0]} of {Path(args[1]).name} ended {done.returncode}: {lines[-1] if lines else 'no message'}")
    return done.stdout.decode("ascii")


def version_of(library: Path) -> str:
    return json.loads(child("_version", str(library)))


def keep(folder: Path, ref: str = "HEAD") -> list[dict]:
    """Part 1. The six stand in `folder` afterwards, each as the list says."""
    entries = load_list()
    if [e["package"] for e in entries] != list(NUMBERS):
        raise Refused("the list does not name the six numbers in order")
    check_kept(folder, entries)
    found = find_in_history(ref)
    for entry in entries:
        if found[entry["package"]] != entry["commit"]:
            raise Refused(f"{entry['package']}: history gives {found[entry['package']]}, the list {entry['commit']}")
    folder.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        path = kept_path(folder, entry["package"])
        if not os.path.lexists(path):
            data = library_at(entry["commit"])
            if len(data) != entry["bytes"] or sha256(data) != entry["sha256"]:
                raise Refused(f"{entry['package']}: the library of history is not the list's")
            with open(path, "xb") as out:  # never over a file
                out.write(data)
        check_file(folder, entry)
        answer = version_of(path)
        if answer != entry["ss_version"]:
            raise Refused(f"{entry['package']}: ss_version answers {answer!r}, the list {entry['ss_version']!r}")
    return entries


def list_from_history(ref: str, work: Path) -> dict:
    """The tracked list's content, made from history (`--write-list`)."""
    found = find_in_history(ref)
    libraries = []
    for number in NUMBERS:
        data = library_at(found[number])
        with open(kept_path(work, number), "xb") as out:
            out.write(data)
        libraries.append({"package": number, "commit": found[number], "sha256": sha256(data),
                          "bytes": len(data), "ss_version": version_of(kept_path(work, number))})
    return {"libraries": libraries}


# ----------------------------------------------------------------- corpus ----

# Words no dictionary holds. The questions name these, so they are planted.
ANCHORS = ("quillard", "vorbelin", "vorbelan", "plumbex", "tarnish", "glorb", "glorbed", "glorbing", "quillards")
CORPUS_FILES = (
    "glimmerwick.md", "notes/quillard-ledger.md", "notes/day-plan.md", "notes/vorbel-list.md",
    "lists/plain.txt", "lists/table.csv", "data/record.json", "data/settings.yaml",
    "data/copy-a.txt", "data/copy-b.txt", "logs/run.log", "src/tool.py", "MEMO", "deep/er/still/leaf.md",
)


def corpus_files(seed: int = SEED) -> dict[str, str]:
    """{path: text}, the same for the same seed."""
    rng = random.Random(seed)
    consonants, vowels = "bdfgklmnprstvz", "aeiou"
    pool = sorted({"".join(rng.choice(consonants) + rng.choice(vowels) for _ in range(3)) for _ in range(90)})

    def sentence() -> str:
        words = [rng.choice(ANCHORS) if rng.random() < 0.22 else rng.choice(pool) for _ in range(rng.randint(6, 12))]
        return " ".join(words).capitalize() + "."

    def paragraph() -> str:
        return " ".join(sentence() for _ in range(rng.randint(2, 4)))

    files = {}
    for path in CORPUS_FILES:
        if path.endswith(".md"):
            text = f"# {rng.choice(pool).capitalize()} {rng.choice(pool)}\n\n{paragraph()}\n\n"
            for _ in range(rng.randint(2, 6)):
                text += f"## {rng.choice(pool).capitalize()}\n\n{paragraph()}\n\n{paragraph()}\n\n"
        elif path.endswith(".csv"):
            text = "item,count,price\n" + "".join(
                f"{rng.choice(pool)},{rng.randint(1, 90)},{rng.randint(1, 400) / 4:.2f}\n" for _ in range(30))
        elif path.endswith(".json"):
            text = json.dumps({rng.choice(pool): sentence() for _ in range(12)}, indent=1) + "\n"
        elif path.endswith(".yaml"):
            text = "".join(f"{word}: {rng.randint(1, 999)}\n" for word in rng.sample(pool, 12))
        elif path.endswith(".log"):
            text = "".join(f"2026-0{rng.randint(1, 9)}-1{rng.randint(0, 9)} {sentence()}\n" for _ in range(60))
        elif path.endswith(".py"):
            text = "".join(f"def {word}(x):\n    return x + {i}  # {rng.choice(ANCHORS)}\n\n"
                           for i, word in enumerate(rng.sample(pool, 8)))
        else:
            text = "".join(f"{paragraph()}\n" for _ in range(rng.randint(3, 40)))
        files[path] = text
    files["notes/quillard-ledger.md"] += "The quillard vask stays dry on 2026-03-14 and costs 12.50.\n"
    files["notes/day-plan.md"] = "---\ntitle: Vask plan\ndate: 2026-02-01\n---\n\n" + files["notes/day-plan.md"]
    files["lists/plain.txt"] += "a quíllard and a QUILLARD by the vask\n"
    files["data/copy-b.txt"] = files["data/copy-a.txt"]
    return files


def write_corpus(corpus: Path, seed: int = SEED) -> None:
    """Writes the corpus; one already there must be the seed's, and is left."""
    files = corpus_files(seed)
    if os.path.lexists(corpus):
        there = {p.relative_to(corpus).as_posix(): p.read_bytes() for p in corpus.rglob("*") if p.is_file()}
        if there != {path: text.encode("utf-8") for path, text in files.items()}:
            raise Refused("the corpus already there is not this seed's; left as it is")
        return
    for path, text in files.items():
        target = corpus / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as out:
            out.write(text.encode("utf-8"))
        os.utime(target, (MTIME, MTIME))


# -------------------------------------------------- one library's process ----


def load(library: str):
    lib = ctypes.CDLL(library)
    text, pointer, handle, size = ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t
    lib.ss_version.restype = text
    lib.ss_last_error.restype = text
    lib.ss_open.argtypes, lib.ss_open.restype = [text], handle
    lib.ss_close.argtypes, lib.ss_close.restype = [handle], None
    lib.ss_free.argtypes, lib.ss_free.restype = [pointer], None
    lib.ss_index_folder.argtypes, lib.ss_index_folder.restype = [text, text, text], pointer
    lib.ss_status.argtypes, lib.ss_status.restype = [handle], pointer
    lib.ss_query.argtypes, lib.ss_query.restype = [handle, text, pointer, size, size, text], pointer
    for name in ("ss_evidence", "ss_find", "ss_scan", "ss_outline", "ss_read_span", "ss_profile",
                 "ss_folder_profile", "ss_list_files", "ss_roots"):
        function = getattr(lib, name)
        function.argtypes, function.restype = [handle, text], pointer
    return lib


def take(lib, pointer) -> str:
    """The whole answer; a refusal is an answer too."""
    if not pointer:
        return "ERROR " + lib.ss_last_error().decode("utf-8", "surrogateescape")
    answer = ctypes.string_at(pointer)
    lib.ss_free(pointer)
    return answer.decode("utf-8", "surrogateescape")


def write_folder(library: str, index: str, corpus: str, variant: str) -> str:
    lib = load(library)
    options = json.dumps({"filename_index": variant == "names"}).encode()
    report = take(lib, lib.ss_index_folder(index.encode(), corpus.encode(), options))
    if report.startswith("ERROR"):
        raise SystemExit(f"ss_index_folder: {report}")
    return report


QUERIES = (
    "quillard", "quillard vask", "\"quillard vask\"", "plumbex tarnish", "Quíllard", "QUILLARD",
    "quillards", "glorb", "glorbing", "quilard", "plumbx tarnsh", "glimmerwick", "ledger", "vorbel",
    "vorbelin vorbelan", "zzlorp", "quillard zzlorp", "tarnish", "plain", "", "?!",
)
QUERY_OPTIONS = (
    ("default", None),
    ("lexical", {"retrieval_mode": "lexical"}),
    ("vector", {"retrieval_mode": "vector"}),
    ("hybrid-k", {"retrieval_mode": "hybrid", "candidate_k": 10}),
    ("prefix", {"retrieval_mode": "lexical", "path_prefix": "notes/"}),
    ("labels", {"retrieval_mode": "lexical", "principal_labels": ["keepers"]}),
    ("no-roots", {"retrieval_mode": "lexical", "roots": ["nowhere"]}),
    ("content", {"retrieval_mode": "lexical", "search_field": "content"}),
    ("filename", {"retrieval_mode": "lexical", "search_field": "filename"}),
    ("both", {"retrieval_mode": "lexical", "search_field": "both"}),
)
SPAN_FILES = ("notes/quillard-ledger.md", "notes/day-plan.md", "lists/plain.txt", "lists/table.csv",
              "data/copy-a.txt", "src/tool.py", "MEMO", "notes/absent.md")


def ask(library: str, index: str) -> list[list[str]]:
    """Every question over one folder: [[key, whole answer], ...]."""
    lib = load(library)
    handle = lib.ss_open(index.encode())
    if not handle:
        raise SystemExit("ss_open: " + lib.ss_last_error().decode("utf-8", "replace"))
    answers: list[list[str]] = []

    def add(key: str, pointer) -> str:
        answers.append([key, take(lib, pointer)])
        return answers[-1][1]

    def request(function: str, key: str, fields: dict) -> str:
        return add(f"{function} {key}", getattr(lib, "ss_" + function)(handle, json.dumps(fields).encode()))

    add("status", lib.ss_status(handle))
    ids: list[str] = []
    for n, query in enumerate(QUERIES):
        for tag, options in QUERY_OPTIONS:
            raw = None if options is None else json.dumps(options).encode()
            top_k = 10 if tag == "lexical" else 5
            answer = add(f"query [{n}] {tag}", lib.ss_query(handle, query.encode(), None, 0, top_k, raw))
            if tag == "lexical" and not answer.startswith("ERROR"):
                ids += [r["chunk_id"] for r in json.loads(answer)["results"][:2] if r["chunk_id"] not in ids]
        for mode in ("words", "phrase", "prefix"):
            request("find", f"[{n}] {mode}", {"query": query, "mode": mode})
    request("evidence", "found", {"ids": ids[:12] + ["absent"]})
    request("evidence", "scoped", {"ids": ids[:4], "path_prefix": "notes/"})
    first = request("find", "page", {"query": "quillard", "page_size": 2})
    if not first.startswith("ERROR") and json.loads(first)["next_cursor"]:
        request("find", "next page", {"query": "quillard", "page_size": 2, "cursor": json.loads(first)["next_cursor"]})
    request("find", "path", {"query": "quillard", "path_prefix": "lists/"})
    for tag, fields in (("literal", {"pattern": "quillard"}), ("phrase", {"pattern": "quillard vask"}),
                        ("regex", {"pattern": "vorbel(in|an)", "mode": "regex"}),
                        ("word", {"pattern": "glorb", "whole_word": True, "context_lines": 2}),
                        ("glob", {"pattern": "plumbex", "name_glob": "*.md", "case": "sensitive"}),
                        ("page", {"pattern": "tarnish", "page_size": 3, "max_hits_per_file": 2}),
                        ("absent", {"pattern": "zzlorp"})):
        answer = request("scan", tag, fields)
        if tag == "page" and not answer.startswith("ERROR") and json.loads(answer)["next_cursor"]:
            request("scan", "next page", {**fields, "cursor": json.loads(answer)["next_cursor"]})
    roots = request("roots", "all", {})
    request("roots", "none", {"roots": ["nowhere"]})
    root_id = json.loads(roots)["roots"][0]["root_id"]
    for path in SPAN_FILES:
        request("outline", path, {"root_id": root_id, "path": path})
        request("read_span", path, {"root_id": root_id, "path": path, "start_line": 1, "end_line": 4, "context_lines": 1})
        request("profile", path, {"root_id": root_id, "path": path})
    request("read_span", "clamped", {"root_id": root_id, "path": "lists/table.csv", "start_line": 28, "end_line": 90})
    request("folder_profile", "all", {})
    request("folder_profile", "prefix", {"path_prefix": "notes/"})
    request("list_files", "all", {})
    request("list_files", "page", {"page_size": 4, "path_prefix": "data/"})
    request("list_files", "pending", {"status": "pending"})
    lib.ss_close(handle)
    return answers


# ------------------------------------------------------------- comparison ----

# Functions of which one answer at least must hold something, or a green is empty.
KINDS = ("status", "query", "evidence", "find", "scan", "outline", "read_span", "profile",
         "folder_profile", "list_files", "roots")


def vacuous(answers: dict[str, str]) -> list[str]:
    said = set()
    for key, answer in answers.items():
        if not answer.startswith("ERROR") and not re.search(r'"(results|hits|files)":\[\]', answer):
            said.add(key.split(" ")[0])
    return [kind for kind in KINDS if kind not in said]


def different(a: dict[str, str], b: dict[str, str]) -> list[str]:
    return [key for key in sorted(set(a) | set(b)) if a.get(key) != b.get(key)]


def index_folder(folder: Path, library: Path, tag: str, variant: str) -> Path:
    index = folder / f"index-{tag}-{variant}"
    if os.path.lexists(index):
        if not (index / "MANIFEST").is_file():
            raise Refused(f"index-{tag}-{variant} is there without a MANIFEST; left as it is")
    else:
        child("_write", str(library), str(index), str(folder / f"corpus-{SEED}"), variant)
    return index


def compare(folder: Path, out=sys.stdout) -> int:
    """Part 2, over a folder `keep` has filled. Returns the exit status."""
    entries = load_list()
    for entry in entries:
        check_file(folder, entry)
    today = ROOT / LIBRARY
    digest = sha256(today.read_bytes())
    tag = next((e["package"] for e in entries if e["sha256"] == digest), f"today-{digest[:12]}")
    older = [e["package"] for e in entries if e["sha256"] != digest]
    write_corpus(folder / f"corpus-{SEED}")
    total, empty, differences = 0, [], []
    for variant in VARIANTS:
        own = index_folder(folder, today, tag, variant)
        todays = dict(json.loads(child("_ask", str(today), str(own))))
        if ('"filename_policy_id"' in todays["status"]) != (variant == "names"):
            raise Refused(f"index-{tag}-{variant}: file-name sections are not as asked")
        empty += [f"today {variant} {kind}" for kind in vacuous(todays)]
        print(f"{variant}: today ({tag}) on its own folder: {len(todays)} answers", file=out)
        for number in older:
            library = kept_path(folder, number)
            index = index_folder(folder, library, number, variant)
            theirs = dict(json.loads(child("_ask", str(library), str(index))))
            here = dict(json.loads(child("_ask", str(today), str(index))))
            if ('"filename_policy_id"' in theirs["status"]) != (variant == "names"):
                raise Refused(f"index-{number}-{variant}: file-name sections are not as asked")
            empty += [f"{number} {variant} {kind}" for kind in vacuous(theirs)]
            first, second = different(theirs, here), different(here, todays)
            total += len(set(theirs) | set(here)) + len(set(here) | set(todays))
            print(f"{variant}: {number}: its own answers {len(theirs)}; differing from today's on its folder {len(first)}; "
                  f"today's on its folder from today's on today's {len(second)}", file=out)
            for label, keys, a, b in ((f"{number} own / today on {number}'s", first, theirs, here),
                                      (f"today on {number}'s / today on own", second, here, todays)):
                for key in keys:
                    differences.append(key)
                    print(f"DIFFERENT {variant} {label}: {key}\n  {a.get(key, '<missing>')[:300]!r}\n"
                          f"  {b.get(key, '<missing>')[:300]!r}", file=out)
    print(f"comparisons: {total}; differing: {len(differences)}", file=out)
    if differences:
        return 1
    if empty:
        print("vacuous, no answer with anything in it: " + ", ".join(empty), file=out)
        return 2
    return 0


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("_version", "_write", "_ask"):
        if argv[0] == "_version":
            answer = load(argv[1]).ss_version().decode()
        elif argv[0] == "_write":
            answer = write_folder(*argv[1:5])
        else:
            answer = ask(*argv[1:3])
        print(json.dumps(answer))
        return 0
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", nargs="?", help="a folder outside the repository")
    parser.add_argument("--keep-only", action="store_true")
    parser.add_argument("--ref", default="HEAD", help="whose history is searched")
    parser.add_argument("--write-list", metavar="NEW", help="write the list made from history into a new file")
    args = parser.parse_args(argv)
    try:
        if args.write_list:
            with tempfile.TemporaryDirectory() as work:
                made = list_from_history(args.ref, Path(work))
            with open(args.write_list, "x", encoding="utf-8") as out:
                out.write(json.dumps(made, indent=2) + "\n")
            return 0
        if not args.folder:
            parser.error("the folder is required")
        folder = Path(args.folder).resolve()
        if folder == ROOT or ROOT in folder.parents:
            raise Refused("the folder must be outside the repository")
        there = next(p for p in (folder, *folder.parents) if p.exists())
        if subprocess.run(["git", "-C", str(there), "rev-parse", "--show-toplevel"], capture_output=True).returncode == 0:
            raise Refused("the folder lies in a git working tree")
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            raise Refused("the libraries are macOS arm64")
        for entry in keep(folder, args.ref):
            print(f"kept {entry['package']} {entry['commit'][:8]} {entry['sha256']} {entry['bytes']} "
                  f"ss_version {entry['ss_version']}")
        return 0 if args.keep_only else compare(folder)
    except Refused as why:
        print(f"refused: {why}", file=sys.stderr)
        return 2
    except OSError as why:
        print(f"could not run: {why}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
