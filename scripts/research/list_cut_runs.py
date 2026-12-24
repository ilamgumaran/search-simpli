#!/usr/bin/env python3
"""The lists that a cut is judged on: `list-cut-run-v1` run files (S8-T20).

    list_cut_runs.py products --set DIR --searchd PATH --work DIR --out RUN.json [--bound-binary PATH]
    list_cut_runs.py tamil    --set DIR --searchd PATH --work DIR --out RUN.json [--bound-binary PATH]
    list_cut_runs.py text --form question|query [--judgments FILE]
                              --searchd PATH --work DIR --out RUN.json [--bound-binary PATH]

`products` is a folder with `product.csv`, `query.csv` and `label.csv`
(tab-separated); `tamil` is the set `scripts/public_set_run.py` reads; `text`
is this repository's judged set and the corpus
`scripts/gen_text_search_corpus.py` makes for it. `--work` must not exist;
`--work` and `--out` must lie outside the repository and the set's folder.

Every question is asked as `searchd evidence INDEX TEXT --search-field content
--top-k 100` of an index written by `searchd index CORPUS --out INDEX`, and the
rows are kept as they come. With this field a row has `fused_score` and
`lexical_score`: the run file's `score` is the first, `lexical` the second.

Grades: 2 relevant, 1 partly, 0 judged irrelevant (text: a stale range), null
not judged. `unit` is a digest of what relevance is counted by: the product id,
the document id, or for the text set the file's path with the number of the
first judged part the passage holds, else with the passage's first line.
`relevant_judged` counts the units graded 2 in the set. `asked` counts the
questions that were answered; `questions` is `asked` plus `refused`.

No cut and no measure of a cut is computed. What is printed or written holds no
text, id, file name or path of a set.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_text_search_corpus as corpus_mod  # noqa: E402
import prepare_wands_smoke as wands  # noqa: E402
import public_set_run as public  # noqa: E402
import text_search_score as scorer  # noqa: E402

Refused = public.Refused

SCHEMA = "list-cut-run-v1"
FIELD = "content"
PRODUCT_MAX_CHARS = 1_500  # prepare_wands_smoke.py's default
PRODUCT_GRADES = dict(wands.LABEL_GRADES, Irrelevant=0)
FORMS = {"question": "typed", "query": "query"}  # the form's name here: in text_search_score
BOUND_MEMBER = "research_lexical_bound"


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def half_of(q: str) -> str:
    return "A" if q[0] in "01234567" else "B"


# ---------------------------------------------------------------- the sets
#
# A loaded set is {"name", "files": {path: bytes}, "all_read": bool,
# "questions": [{"id", "text", "no_answer", "relevant_judged", "judge"}]},
# where judge(row) gives (grade, unit key) for one row of an answer.


def by_judged_id(ids_by_path: dict[str, str], grades: dict[str, int], otherwise=None):
    """Judge a row by the thing its file is: its grade, and its id as the unit."""
    def judge(row: dict):
        key = ids_by_path[row["path"]]
        return grades.get(key, otherwise), key
    return judge


def load_products(folder: Path) -> dict:
    try:
        products = wands._read_tsv(folder / "product.csv")
        queries = wands._read_tsv(folder / "query.csv")
        labels = wands._read_tsv(folder / "label.csv")
        by_product = {row["product_id"]: row for row in products}
        by_query = {row["query_id"]: row["query"] for row in queries}
        files, ids_by_path = {}, {}
        for key, row in by_product.items():
            name = wands._product_path(key)
            ids_by_path[name] = key
            files[name] = wands._render_product(row, PRODUCT_MAX_CHARS).encode("utf-8")
        judged = [(row["query_id"], row["product_id"], row["label"]) for row in labels]
    except Exception:  # the message could hold a row
        raise Refused("The product set does not have the expected shape.") from None
    if len(by_product) != len(products):
        raise Refused("A product id is double.")
    if len(by_query) != len(queries):
        raise Refused("A question id is double.")
    if len(files) != len(by_product):
        raise Refused("Two product ids give one file name.")
    grades: dict[str, dict[str, int]] = {key: {} for key in by_query}
    conflicting = set()
    for query, product, label in judged:
        if query not in by_query or product not in by_product:
            raise Refused("A judgement names a question or a product that is not there.")
        if label not in PRODUCT_GRADES:
            raise Refused("A judgement has a label that is not one of the three.")
        if grades[query].setdefault(product, PRODUCT_GRADES[label]) != PRODUCT_GRADES[label]:
            conflicting.add((query, product))
    if conflicting:
        raise Refused(f"{len(conflicting)} question and product pairs are judged with two different labels "
                      f"({len({q for q, _ in conflicting})} questions); no rule says which holds.")
    questions = [{"id": key, "text": text, "no_answer": False,
                  "relevant_judged": sum(1 for g in grades[key].values() if g == 2),
                  "judge": by_judged_id(ids_by_path, grades[key])}
                 for key, text in by_query.items()]
    return {"name": "products", "files": files, "all_read": True, "questions": questions}


def load_tamil(folder: Path) -> dict:
    data = public.load_set(folder)
    ids_by_path = {public.document_name(n): key for n, key in enumerate(data["document_ids"], 1)}
    files = {public.document_name(n): text.encode("utf-8") for n, text in enumerate(data["documents"], 1)}
    questions = []
    for place, (key, text) in enumerate(zip(data["question_ids"], data["questions"]), 1):
        grades = {data["document_ids"][n - 1]: 2 for n in data["relevant"][place]}
        questions.append({"id": key, "text": text, "no_answer": False, "relevant_judged": len(grades),
                          "judge": by_judged_id(ids_by_path, grades)})
    return {"name": "tamil", "files": files, "all_read": True, "questions": questions}


def judge_text(question: dict):
    """2: holds a judged range of a part; 0: holds a stale one and no judged
    one; 1: of a file the question names; else null."""
    def judge(row: dict):
        for number, part in enumerate(question["parts"], 1):
            if any(scorer.holds(row, r) for r in part["ranges"]):
                return 2, f"{row['path']}\tpart\t{number}"
        unit = f"{row['path']}\tline\t{row['start_line']}"
        if any(scorer.holds(row, r) for r in question.get("stale", [])):
            return 0, unit
        return (1 if row["path"] in question["files"] else None), unit
    return judge


def load_text(judgments: Path, form: str) -> dict:
    data = json.loads(judgments.read_text(encoding="utf-8"))
    if scorer.validate_judgments(data):
        raise Refused("The judgments are malformed.")
    files = corpus_mod.build_corpus(corpus_mod.SEED)
    if corpus_mod.corpus_digest(files) != data["corpus"]["corpus_sha256"]:
        raise Refused("The generated corpus is not the judged one.")
    questions = [{"id": q["id"], "text": scorer.text_of(q, FORMS[form]), "no_answer": q["kind"] == "no-answer",
                  "relevant_judged": len({(r["path"], n) for n, part in enumerate(q["parts"], 1)
                                          for r in part["ranges"]}),
                  "judge": judge_text(q)}
                 for q in data["questions"]]
    return {"name": f"text-{form}", "files": files, "all_read": False, "questions": questions}


# ---------------------------------------------------------------- asking


def answer(binary: Path, args: list[str], work: Path) -> dict | None:
    """The engine's answer, or None where it refuses the question."""
    try:
        done = public.searchd(binary, args, work)
    except (OSError, ValueError):  # the system refuses the command: too long, or a NUL
        return None
    return json.loads(done.stdout) if done.returncode == 0 else None


def compared(envelope: dict) -> list[tuple]:
    return [(r["path"], r["start_line"], r["end_line"], r["fused_score"], r.get("lexical_score"))
            for r in envelope["evidence"]]


def bound_of(envelope: dict, second: dict | None) -> tuple[float | None, str | None]:
    """The bound, or None and why not."""
    if second is None:
        return None, "failed"
    if compared(second) != compared(envelope):
        return None, "differed"
    if second.get(BOUND_MEMBER) is None:
        return None, "without"
    return second[BOUND_MEMBER], None


def result_row(row: dict, judge) -> dict:
    grade, unit = judge(row)
    return {"score": row["fused_score"], "lexical": row.get("lexical_score"),
            "bytes": len(row["content"].encode("utf-8")), "grade": grade, "unit": sha256_hex(unit)[:16]}


def run(loaded: dict, binary: Path, work: Path, bound_binary: Path | None) -> tuple[dict, dict]:
    """The run file's object, and the figures that are only printed."""
    corpus, index = work / "corpus", work / "index"
    for name, data in loaded["files"].items():
        target = corpus / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    public.checked(public.searchd(binary, ["index", str(corpus), "--out", str(index)], work), "index", work)
    indexed = public.indexed_count(binary, index, work)
    if loaded["all_read"] and indexed != len(loaded["files"]):
        raise Refused(f"The engine indexed {indexed} of {len(loaded['files'])} files.")

    bound_counts = {"failed": 0, "differed": 0, "without": 0}
    out, refused = [], 0
    for question in loaded["questions"]:
        args = public.question_args(index, question["text"], FIELD)
        envelope = answer(binary, args, work)
        bound, results = None, []
        if envelope is None:
            refused += 1
            if refused > public.REFUSED_LIMIT:
                raise Refused(f"searchd refused more than {public.REFUSED_LIMIT} questions.")
        else:
            results = [result_row(row, question["judge"]) for row in envelope["evidence"]]
            if bound_binary is not None:
                bound, why = bound_of(envelope, answer(bound_binary, args, work))
                if why:
                    bound_counts[why] += 1
        q = sha256_hex(question["id"])
        out.append({"q": q, "half": half_of(q), "no_answer": question["no_answer"], "refused": envelope is None,
                    "bound": bound, "relevant_judged": question["relevant_judged"], "results": results})
    out.sort(key=lambda entry: entry["q"])

    grades = [row["grade"] for entry in out for row in entry["results"]]
    by_grade = {str(g): grades.count(g) for g in (2, 1, 0)}
    by_grade["null"] = grades.count(None)
    record = {"schema": SCHEMA, "set": loaded["name"], "field": FIELD, "top_k": public.TOP_K,
              "engine": {"searchd_sha256": hashlib.sha256(binary.read_bytes()).hexdigest()},
              "counts": {"questions": len(out), "asked": len(out) - refused, "refused": refused,
                         "rows": len(grades), "by_grade": by_grade},
              "questions": out}
    aside = {"files": len(loaded["files"]), "indexed": indexed}
    if bound_binary is not None:
        aside["bound"] = bound_counts
    return record, aside


# ---------------------------------------------------------------- the command


def check_places(out: Path, work: Path, set_folder: Path | None) -> None:
    if out.exists():
        raise Refused("--out exists already.")
    if work.exists():
        raise Refused("--work exists already.")
    for name, path in (("--out", out), ("--work", work)):
        if public.inside(path, ROOT):
            raise Refused(f"{name} lies inside the repository.")
        if set_folder is not None and public.inside(path, set_folder):
            raise Refused(f"{name} lies inside the set's folder.")
    if not out.parent.is_dir():
        raise Refused("The folder of --out is not there.")


def parser() -> public.Parser:
    top = public.Parser(description="Write list-cut run files.", allow_abbrev=False)
    subs = top.add_subparsers(dest="command", required=True)
    for command in ("products", "tamil", "text"):
        sub = subs.add_parser(command, allow_abbrev=False)
        if command == "text":
            sub.add_argument("--form", required=True, choices=tuple(FORMS))
            sub.add_argument("--judgments", type=Path, default=scorer.DEFAULT_JUDGMENTS)
        else:
            sub.add_argument("--set", type=Path, required=True, dest="set_folder")
        for flag in ("--searchd", "--work", "--out"):
            sub.add_argument(flag, type=Path, required=True)
        sub.add_argument("--bound-binary", type=Path)
    return top


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        set_folder = None if args.command == "text" else args.set_folder.resolve()
        out, work, binary = args.out.resolve(), args.work.resolve(), args.searchd.resolve()
        bound_binary = args.bound_binary.resolve() if args.bound_binary else None
        check_places(out, work, set_folder)
        if not binary.is_file():
            raise Refused("--searchd is not a file.")
        if bound_binary is not None and not bound_binary.is_file():
            raise Refused("--bound-binary is not a file.")
        if args.command == "text":
            loaded = load_text(args.judgments, args.form)
        else:
            loaded = (load_products if args.command == "products" else load_tamil)(set_folder)
        work.mkdir(parents=True)
        record, aside = run(loaded, binary, work, bound_binary)
        text = json.dumps(record, indent=1) + "\n"
        with out.open("x", encoding="utf-8") as handle:
            handle.write(text)
        print(f"set {record['set']}: files {aside['files']}, indexed {aside['indexed']}")
        print("counts " + json.dumps(record["counts"]))
        if "bound" in aside:
            print("bound answers " + json.dumps(aside["bound"]))
        print(f"run file sha256 {sha256_hex(text)}")
    except Refused as refusal:
        print(f"list_cut_runs: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:  # a traceback or an OSError would show paths or text
        print(f"list_cut_runs: failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
