#!/usr/bin/env python3
"""S9-T14, the vision's T-14: one collection, cut into many indexes.

Cuts a folder by file into N parts by three rules (`random`: each file's part
drawn from the seed; `folder`: the first folder of the path, the folders in
order dealt to the parts in turn; `uneven`: part 0 holds nine tenths of the
files, the rest dealt to the others), builds each part and the whole with
`searchd index --filename-index`, and shows with whole answers that today's
lists do not join.

First (ruling 8) the whole is compared with one part that holds everything, on
what `compare_answers.py` asks of a named set: `query`, `evidence`, `search`,
`find`, `serve` and `mcp` (not `outline`, `read-span`, `profile`,
`folder-profile`, `list-files`, `roots`, `read_chunk`, `list_sources`,
`index_status` or the C library). The files cut are those the whole's index
lists. Then, for every cut, the files of the parts, each by path, size and
passages, are counted against the whole's (`list-files`), every
question is asked in `content` mode of each part and of the whole
(`search_knowledge`), and a plain stand-in join, no part of the engine, takes
the parts' lists, sorts by the BM25 score from high to low, then by path, then
by first line, and cuts at k = 10. Each question whose joined list differs from
the whole's is counted once, in the first of: `files` (the files of the list,
counted, differ), `passages` (same files, other passages of them), `order`
(same passages, another order), `scores` (same order, a score differs in its
f32 bits). `short` and `long` count joined lists shorter and longer than the
whole's. The row
`one part` is the join of one part's lists: what the stand-in's own order of
equal scores makes differ.

Usage:
    cut_collection.py --searchd SEARCHD --work NEW_DIR
        (--queries D-J2 | --folder DIR --queries FILE) [--parts N ...]
        [--rule random|folder|uneven ...] [--seed N] [--double] [--empty]
        [--other-analyser] [--damage] [--may-differ FIELD ...]

`--double` copies one file into a second part; `--empty` adds one empty part;
`--other-analyser` builds one part with `--analyzer v1`; `--damage` changes one
byte in a copy of one part's index, which is then named as failing and its cut
is not joined. No question's text, no answer and no name of a file of the
folder is printed; the names of wrongly counted files go to a file in `--work`.
`--work` keeps a full copy of the folder for every cut and one more; nothing
removes them. It may not lie inside `--folder`.

Exit status: 0 every cut was made and measured (a difference of a joined list
is not judged), 1 the files of a cut's parts are not the whole's, or one part
holding everything does not answer as the whole does, 2 a part failed or the
run could not be made. Nothing is removed; `--work` must be new or empty.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also under `-I`
import compare_answers as comparer  # noqa: E402
from compare_order import float_bits, hits_of  # noqa: E402

K = comparer.TOP_K
RULES = ("random", "folder", "uneven")
KINDS = ("files", "passages", "order", "scores")

# ---------------------------------------------------------------- the cut ----


def files_of(folder: Path) -> list[str]:
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*")
                  if p.is_file() and not p.is_symlink())


def cut(files: list[str], n: int, rule: str, seed: int) -> list[list[str]]:
    """The files in n parts, each file in exactly one; some may be empty."""
    parts: list[list[str]] = [[] for _ in range(n)]
    draw = random.Random(seed)
    if rule == "random":
        for f in files:
            parts[draw.randrange(n)].append(f)
    elif rule == "folder":
        first = {f: f.split("/", 1)[0] if "/" in f else "" for f in files}
        place = {name: i % n for i, name in enumerate(sorted(set(first.values())))}
        for f in files:
            parts[place[first[f]]].append(f)
    elif rule == "uneven":
        mixed = list(files)
        draw.shuffle(mixed)
        most = len(files) if n == 1 else (9 * len(files) + 5) // 10
        parts[0] = mixed[:most]
        for i, f in enumerate(mixed[most:]):
            parts[1 + i % (n - 1)].append(f)
    else:
        raise ValueError(rule)
    return [sorted(p) for p in parts]


def double(parts: list[list[str]], seed: int) -> str:
    """One file drawn from the seed goes into the next part as well."""
    if len(parts) < 2:
        raise comparer.Incomplete("--double needs two parts or more")
    name = random.Random(seed).choice(sorted(f for p in parts for f in p))
    at = next(i for i, p in enumerate(parts) if name in p)
    parts[(at + 1) % len(parts)].append(name)
    parts[(at + 1) % len(parts)].sort()
    return name


def lay_out(folder: Path, files: list[str], target: Path) -> None:
    target.mkdir(parents=True)
    for f in files:
        (target / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / f, target / f)


def check_files(whole: collections.Counter, parts: list[collections.Counter], doubled: list[str]) -> list[str]:
    """Where the parts' files, counted, are not the whole's (with the doubles)."""
    wanted = whole + collections.Counter(doubled)
    got = sum(parts, collections.Counter())
    return [f"lost: {f}" for f in sorted((wanted - got).elements())] \
        + [f"too many: {f}" for f in sorted((got - wanted).elements())]


# --------------------------------------------------------------- the join ----


def first_line(hit) -> int:
    return int(hit.label.rsplit(":", 1)[1].split("-")[0])


def join(lists: list[list], k: int = K) -> list:
    """The stand-in: no part of the engine, only a sort."""
    every = [h for hits in lists for h in hits]
    return sorted(every, key=lambda h: (-h.score, h.file[1], first_line(h)))[:k]


def kind_of(whole: list, joined: list) -> str | None:
    """The first way in which the joined list differs from the whole's."""
    if collections.Counter(h.file for h in whole) != collections.Counter(h.file for h in joined):
        return "files"
    if collections.Counter(h.label for h in whole) != collections.Counter(h.label for h in joined):
        return "passages"
    if [h.label for h in whole] != [h.label for h in joined]:
        return "order"
    if [float_bits(h.score) for h in whole] != [float_bits(h.score) for h in joined]:
        return "scores"
    return None


def count(whole: list[list], per_part: list[list[list]]) -> dict[str, int]:
    """Over all questions: `whole[q]` and `per_part[p][q]` are lists of hits."""
    found = dict.fromkeys(("differ", *KINDS, "short", "long"), 0)
    for q, expected in enumerate(whole):
        joined = join([lists[q] for lists in per_part])
        kind = kind_of(expected, joined)
        if kind:
            found["differ"] += 1
            found[kind] += 1
        found["short"] += len(joined) < len(expected)
        found["long"] += len(joined) > len(expected)
    return found


# ----------------------------------------------------------- the programs ----


def build(searchd: str, folder: Path, index: Path, extra: list[str]) -> None:
    done = subprocess.run([searchd, "index", str(folder), "--out", str(index), "--filename-index", *extra],
                          capture_output=True, stdin=subprocess.DEVNULL, timeout=600)
    if done.returncode != 0:
        raise comparer.Incomplete(f"index ended {done.returncode}: {index.name}")


def listed(searchd: str, index: Path) -> collections.Counter:
    """The files an index lists, every page: (path, size, passages)."""
    found: collections.Counter = collections.Counter()
    cursor = None
    while True:
        argv = [searchd, "list-files", str(index), "--json", "--page-size", "1000"]
        argv += ["--cursor", cursor] if cursor else []
        done = subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
        if done.returncode != 0:
            raise comparer.Incomplete(f"list-files ended {done.returncode}: {index.name}")
        page = json.loads(done.stdout)
        found.update((f["path"], f["size"], f["chunks"]) for f in page["files"])
        cursor = page["next_cursor"]
        if not cursor:
            return found


def ask(searchd: str, index: Path, questions: list) -> list[list]:
    """The `content` list of every question, from one server over one index."""
    requests = [{"jsonrpc": "2.0", "id": n, "method": "search_knowledge",
                 "params": {"query": q.text, "retrieval_mode": "lexical", "top_k": K}}
                for n, q in enumerate(questions, 1)]
    lines, status = comparer.rpc_session([searchd, "serve", str(index)], requests, timeout=900)
    comparer.answered(f"serve of {index.name}", lines, requests)
    if status != 0:
        raise comparer.Incomplete(f"serve of {index.name} ended {status}")
    lists = []
    for q, line in zip(questions, lines):
        hits = None if comparer.refused(line) else hits_of(line)
        if hits is None:
            raise comparer.Incomplete(f"{index.name}: question {q.qid} was refused")
        lists.append(hits)
    return lists


def digests(index: Path) -> dict[str, str]:
    return {name: hashlib.sha256(data).hexdigest() for name, data in comparer.index_files(index).items()}


def damage(index: Path, copy: Path) -> str:
    """A copy of the index with one byte of its word file changed."""
    shutil.copytree(index, copy)
    target = sorted(p for p in copy.glob("lexical-*.hyblex"))[0]
    data = bytearray(target.read_bytes())
    data[len(data) // 2] ^= 0x01
    target.write_bytes(bytes(data))
    return target.name


def whole_against_one(args, whole: tuple[Path, Path], one: tuple[Path, Path], questions: list, out) -> tuple:
    """Ruling 8: every answer of the whole and of one part with everything."""
    answers = {}
    for name, (folder, index) in (("whole", whole), ("one part", one)):
        answers[name] = comparer.Answers(name)
        comparer.set_surfaces(args.searchd, None, index, folder, questions, answers[name], {})
    total, differing, per = comparer.compare(answers["whole"], answers["one part"], out,
                                             args.may_differ, hide=True)
    refused = sum(rec[3] for rec in per.values())
    aside = ", ".join(args.may_differ) or "none"
    print(f"whole against one part with everything: answers {total}, differing {differing}, "
          f"refused {refused}, fields set aside: {aside}", file=out)
    return differing, refused


# ------------------------------------------------------------------- run ----


def load(args, work: Path):
    """The folder, and the questions with a path prefix inside it."""
    if args.queries == "D-J2":
        (work / "set").mkdir()
        folder, loaded, _, _ = comparer.load_set("D-J2", work / "set")
        # one folder holds the three roots: the root becomes the first folder
        return folder, [q._replace(root="", rel=f"{q.root}/{q.rel}") for q in loaded]
    folder = Path(args.folder).resolve()
    files = files_of(folder)
    if not files:
        raise comparer.Incomplete("the folder holds no file")
    texts = json.loads(Path(args.queries).read_text(encoding="utf-8"))
    prefix = comparer.prefix_of(files[0])
    return folder, [comparer.Question(f"q{n}", t, "", prefix) for n, t in enumerate(texts, 1)]


def one_cut(args, work: Path, folder: Path, questions: list, whole_files, whole_lists, rule: str, n: int, out) -> int:
    name = f"cut-{rule}-{n}"
    base = work / name
    keys = {key[0]: key for key in whole_files}
    parts = cut(sorted(keys), n, rule, args.seed)
    doubled = [double(parts, args.seed)] if args.double else []
    if args.empty:
        parts.append([])
    other = next(i for i, p in enumerate(parts) if p) if args.other_analyser else None
    indexes = []
    for i, files in enumerate(parts):
        lay_out(folder, files, base / f"part-{i}")
        indexes.append(base / f"index-{i}")
        build(args.searchd, base / f"part-{i}", indexes[i], ["--analyzer", "v1"] if i == other else [])
    built = [digests(index) for index in indexes]
    wrong = check_files(whole_files, [listed(args.searchd, i) for i in indexes], [keys[f] for f in doubled])
    if wrong:
        (work / f"{name}-files-wrong.txt").write_text("\n".join(wrong) + "\n", encoding="utf-8")
        print(f"{name}: FILES WRONG ({len(wrong)}): the names are in {name}-files-wrong.txt in --work", file=out)
        return 1
    sizes = [len(p) for p in parts]
    shape = f"parts {len(parts)}, with files {sum(1 for s in sizes if s)}, largest {max(sizes)}"
    shape += "; doubled 1" if doubled else ""
    shape += f"; part {other} analyzer v1" if other is not None else ""
    if args.damage:
        at = sizes.index(max(sizes))
        changed = damage(indexes[at], base / f"index-{at}-damaged")
        indexes[at] = base / f"index-{at}-damaged"
    for i, index in enumerate(indexes):
        bad = sorted(k for k, v in digests(index).items() if built[i].get(k) != v)
        if bad:
            done = subprocess.run([args.searchd, "list-files", str(index), "--json"], capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=300)
            said = "searchd refuses it" if done.returncode else "searchd opens it without a word"
            print(f"{name}: FAILED part {i}: {', '.join(bad)} is not what was built ({said}); "
                  f"the cut is not joined", file=out)
            return 2
    found = count(whole_lists, [ask(args.searchd, index, questions) for index in indexes])
    total = sum(whole_files.values())
    print(f"{name}: {shape}; files counted {total}+{len(doubled)} = whole; questions {len(questions)}; "
          + ", ".join(f"{k} {v}" for k, v in found.items()), file=out)
    return 0


def run(args, out) -> int:
    work = Path(args.work).resolve()
    if args.folder and Path(args.folder).resolve() in (work, *work.parents):
        raise comparer.Incomplete("--work lies inside --folder")
    if work.exists() and any(work.iterdir()):
        raise comparer.Incomplete(f"not empty: {work}")
    work.mkdir(parents=True, exist_ok=True)
    print(f"sha256 searchd: {hashlib.sha256(Path(args.searchd).read_bytes()).hexdigest()}", file=out)
    folder, questions = load(args, work)
    if not questions:
        raise comparer.Incomplete("no questions")
    files = files_of(folder)
    lay_out(folder, files, work / "one-part" / "folder")
    for side, source in (("whole", folder), ("one-part", work / "one-part" / "folder")):
        build(args.searchd, source, work / f"index-{side}", [])
    whole_files = listed(args.searchd, work / "index-whole")
    print(f"seed {args.seed}; files {len(whole_files)}; questions {len(questions)}; k {K}", file=out)
    differing, refused = whole_against_one(args, (folder, work / "index-whole"),
                                           (work / "one-part" / "folder", work / "index-one-part"), questions, out)
    if differing:
        print("STOP: one part with everything does not answer as the whole does", file=out)
        return 1
    if refused:
        raise comparer.Incomplete("a door refused an answer of the whole or of one part")
    whole_lists = ask(args.searchd, work / "index-whole", questions)
    if not any(whole_lists):
        raise comparer.Incomplete("the whole finds nothing for any question")
    found = count(whole_lists, [ask(args.searchd, work / "index-one-part", questions)])
    print("one part (the stand-in's own order): " + ", ".join(f"{k} {v}" for k, v in found.items()), file=out)
    status = 0
    for n in args.parts:
        for rule in args.rule:
            status = max(status, one_cut(args, work, folder, questions, whole_files, whole_lists, rule, n, out))
    return status


def positive(text: str) -> int:
    if int(text) < 1:
        raise argparse.ArgumentTypeError("needs 1 or more")
    return int(text)


def main(argv: list[str] | None = None, out=None) -> int:
    out = out or sys.stdout
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--searchd", required=True)
    ap.add_argument("--work", required=True, help="a new or empty folder; everything made stays there")
    ap.add_argument("--queries", required=True, help="D-J2, or a JSON list of query strings with --folder")
    ap.add_argument("--folder", help="the collection to cut")
    ap.add_argument("--parts", type=positive, nargs="+", default=[2, 7, 50])
    ap.add_argument("--rule", choices=RULES, nargs="+", default=list(RULES))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--double", action="store_true")
    ap.add_argument("--empty", action="store_true")
    ap.add_argument("--other-analyser", action="store_true")
    ap.add_argument("--damage", action="store_true")
    ap.add_argument("--may-differ", action="append", default=[], metavar="FIELD")
    args = ap.parse_args(argv)
    if (args.queries == "D-J2") == bool(args.folder):
        ap.error("give --queries D-J2, or --folder with --queries FILE")
    try:
        args.searchd = str(Path(shutil.which(args.searchd) or args.searchd).resolve())
        return run(args, out)
    except comparer.Incomplete as problem:
        print(f"INCOMPLETE: {problem}", file=out)
    except subprocess.TimeoutExpired:  # its message would print the command, question and all
        print("INCOMPLETE: a program did not end in time", file=out)
    except OSError as problem:  # its message would print a path
        print(f"INCOMPLETE: {type(problem).__name__}: {problem.strerror}", file=out)
    except Exception as problem:  # any other message may hold a question or an answer
        where = traceback.extract_tb(problem.__traceback__)[-1]
        print(f"INCOMPLETE: {type(problem).__name__} at {Path(where.filename).name}:{where.lineno}", file=out)
    return 2


if __name__ == "__main__":
    sys.exit(main())
