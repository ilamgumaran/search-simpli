#!/usr/bin/env python3
"""The lists that a cut is judged on: `list-cut-run-v2` run files (S8-T20).

    list_cut_runs.py products --set DIR --searchd PATH --work DIR --out FOLDER [--bound-binary PATH]
    list_cut_runs.py tamil    --set DIR --searchd PATH --work DIR --out FOLDER [--bound-binary PATH]
    list_cut_runs.py text [--judgments FILE]
                              --searchd PATH --work DIR --out FOLDER [--bound-binary PATH]

`products` is a folder with `product.csv`, `query.csv` and `label.csv`
(tab-separated); `tamil` is the set `scripts/public_set_run.py` reads; `text`
is this repository's judged set and the corpus
`scripts/gen_text_search_corpus.py` makes for it. `--work` must not exist;
`--work` and `--out` must lie outside the repository and the set's folder.

One index for the set is written by `searchd index CORPUS --out INDEX
--filename-index`, and every question is asked of it as `searchd evidence INDEX
TEXT --search-field F --top-k 100`, F being `content` and `both`; the rows are
kept as they come. `--out` gets one file for each set and field,
`<set>-<field>.json`, the text set being two sets (`text-question`,
`text-query`); none of them may exist. The run file's `score` and `lexical` are
`fused_score` and `lexical_score` under `content`, `score` and
`ranking.lexical.score` under `both`.

Grades: 2 relevant, 1 partly, 0 judged irrelevant (text: a stale range), null
not judged. A product judged twice for a question takes the higher grade;
`judged_twice` counts the pairs whose grades differ. `unit` is a digest of what
relevance is counted by: the product id, the document id, or for the text set
the file's path with the number of the first judged part the passage holds,
else with the passage's first line. `relevant_judged` counts the units graded 2
in the set. `asked` counts the questions that were answered; `questions` is
`asked` plus `refused`.

With `--bound-binary` each answered question is asked a second time of that
program, whose answer holds four more members. Where the rest of the second
answer equals the first, the four are the question's `units`. `units_checked`
counts the second asks, the equal and the differing ones, the rows whose
`lexical` is above `tight` by more than one part in 65,536, and, as `filled`,
the questions that got `units`. `engine` holds the digest of `--searchd` and,
as `bound_binary_sha256`, of `--bound-binary` (null without one).

For the `tamil` set the program also prints of how many questions the `content`
rows differ from those of an index written without `--filename-index`.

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

SCHEMA = "list-cut-run-v2"
FIELDS = ("content", "both")
PRODUCT_MAX_CHARS = 1_500  # prepare_wands_smoke.py's default
PRODUCT_GRADES = dict(wands.LABEL_GRADES, Irrelevant=0)
FORMS = {"question": "typed", "query": "query"}  # the form's name here: in text_search_score
UNIT_MEMBERS = {"held": "research_unit_held", "asked": "research_unit_asked",
                "loose": "research_lexical_bound", "tight": "research_lexical_bound_tight"}
ABOVE = 1 + 1 / 65_536
SET_NAMES = {"products": ("products",), "tamil": ("tamil",), "text": tuple(f"text-{form}" for form in FORMS)}


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def half_of(q: str) -> str:
    return "A" if q[0] in "01234567" else "B"


# ---------------------------------------------------------------- the sets
#
# A loaded set is {"files": {path: bytes}, "all_read": bool, "judged_twice": n,
# "sets": {name: [{"id", "text", "no_answer", "relevant_judged", "judge"}]}},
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
        grade = PRODUCT_GRADES[label]
        before = grades[query].setdefault(product, grade)
        if before != grade:
            conflicting.add((query, product))
            grades[query][product] = max(before, grade)
    questions = [{"id": key, "text": text, "no_answer": False,
                  "relevant_judged": sum(1 for g in grades[key].values() if g == 2),
                  "judge": by_judged_id(ids_by_path, grades[key])}
                 for key, text in by_query.items()]
    return {"files": files, "all_read": True, "judged_twice": len(conflicting), "sets": {"products": questions}}


def load_tamil(folder: Path) -> dict:
    data = public.load_set(folder)
    ids_by_path = {public.document_name(n): key for n, key in enumerate(data["document_ids"], 1)}
    files = {public.document_name(n): text.encode("utf-8") for n, text in enumerate(data["documents"], 1)}
    questions = []
    for place, (key, text) in enumerate(zip(data["question_ids"], data["questions"]), 1):
        grades = {data["document_ids"][n - 1]: 2 for n in data["relevant"][place]}
        questions.append({"id": key, "text": text, "no_answer": False, "relevant_judged": len(grades),
                          "judge": by_judged_id(ids_by_path, grades)})
    return {"files": files, "all_read": True, "judged_twice": 0, "sets": {"tamil": questions}}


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


def load_text(judgments: Path) -> dict:
    data = json.loads(judgments.read_text(encoding="utf-8"))
    if scorer.validate_judgments(data):
        raise Refused("The judgments are malformed.")
    files = corpus_mod.build_corpus(corpus_mod.SEED)
    if corpus_mod.corpus_digest(files) != data["corpus"]["corpus_sha256"]:
        raise Refused("The generated corpus is not the judged one.")
    sets = {f"text-{form}": [{"id": q["id"], "text": scorer.text_of(q, name), "no_answer": q["kind"] == "no-answer",
                              "relevant_judged": len({(r["path"], n) for n, part in enumerate(q["parts"], 1)
                                                      for r in part["ranges"]}),
                              "judge": judge_text(q)}
                             for q in data["questions"]]
            for form, name in FORMS.items()}
    return {"files": files, "all_read": False, "judged_twice": 0, "sets": sets}


# ---------------------------------------------------------------- asking


def answer(binary: Path, args: list[str], work: Path) -> dict | None:
    """The engine's answer, or None where it refuses the question."""
    try:
        done = public.searchd(binary, args, work)
    except (OSError, ValueError):  # the system refuses the command: too long, or a NUL
        return None
    return json.loads(done.stdout) if done.returncode == 0 else None


def rows_of(envelope: dict) -> list[dict]:
    """The rows in order, from either answer: `both` gives `results`, `content` gives `evidence`."""
    if "results" in envelope:
        return [{**r["citation"], "content": r["content"], "score": r["score"],
                 "lexical": r["ranking"]["lexical"]["score"]} for r in envelope["results"]]
    return [{**r, "score": r["fused_score"], "lexical": r.get("lexical_score")} for r in envelope["evidence"]]


def units_of(envelope: dict, second: dict | None) -> tuple[dict | None, bool]:
    """The question's units, or None; and whether the rest of the second answer equals the first."""
    if second is None:
        return None, False
    rest = {key: value for key, value in second.items() if key not in UNIT_MEMBERS.values()}
    if rest != envelope:
        return None, False
    units = {name: second.get(member) for name, member in UNIT_MEMBERS.items()}
    return (None if None in units.values() else units), True


def result_row(row: dict, judge) -> dict:
    grade, unit = judge(row)
    return {"score": row["score"], "lexical": row["lexical"], "bytes": len(row["content"].encode("utf-8")),
            "grade": grade, "unit": sha256_hex(unit)[:16]}


def ask(questions: list[dict], index: Path, field: str, binary: Path, work: Path,
        bound_binary: Path | None) -> tuple[list[dict], dict]:
    """The run file's `questions`, in the order of `q`, and its `units_checked`."""
    checked = {"asked": 0, "equal": 0, "differing": 0, "above_tight": 0, "filled": 0}
    out, refused = [], 0
    for question in questions:
        args = public.question_args(index, question["text"], field)
        envelope = answer(binary, args, work)
        units, results = None, []
        if envelope is None:
            refused += 1
            if refused > public.REFUSED_LIMIT:
                raise Refused(f"searchd refused more than {public.REFUSED_LIMIT} questions.")
        else:
            results = [result_row(row, question["judge"]) for row in rows_of(envelope)]
            if bound_binary is not None:
                units, equal = units_of(envelope, answer(bound_binary, args, work))
                checked["asked"] += 1
                checked["equal" if equal else "differing"] += 1
                if units is not None:
                    checked["filled"] += 1
                    checked["above_tight"] += sum(1 for r in results
                                                  if r["lexical"] is not None and r["lexical"] > units["tight"] * ABOVE)
        q = sha256_hex(question["id"])
        out.append({"q": q, "half": half_of(q), "no_answer": question["no_answer"], "refused": envelope is None,
                    "units": units, "relevant_judged": question["relevant_judged"], "results": results})
    out.sort(key=lambda entry: entry["q"])
    return out, checked


def counts_of(questions: list[dict]) -> dict:
    refused = sum(1 for entry in questions if entry["refused"])
    grades = [row["grade"] for entry in questions for row in entry["results"]]
    by_grade = {str(g): grades.count(g) for g in (2, 1, 0)}
    by_grade["null"] = grades.count(None)
    return {"questions": len(questions), "asked": len(questions) - refused, "refused": refused,
            "rows": len(grades), "by_grade": by_grade}


def write_index(files: dict, work: Path, binary: Path, name: str, flags: list[str], all_read: bool) -> tuple[Path, int]:
    corpus, index = work / "corpus", work / name
    public.checked(public.searchd(binary, ["index", str(corpus), "--out", str(index), *flags], work), "index", work)
    indexed = public.indexed_count(binary, index, work)
    if all_read and indexed != len(files):
        raise Refused(f"The engine indexed {indexed} of {len(files)} files.")
    return index, indexed


def differing_without_names(questions: list[dict], index: Path, plain: Path, binary: Path, work: Path) -> int:
    """Of how many questions the `content` answer's rows differ between the two indexes."""
    def rows(at: Path, text: str):
        envelope = answer(binary, public.question_args(at, text, "content"), work)
        return None if envelope is None else envelope["evidence"]
    return sum(1 for q in questions if rows(index, q["text"]) != rows(plain, q["text"]))


def run(loaded: dict, binary: Path, work: Path, bound_binary: Path | None) -> tuple[dict, dict]:
    """The run files' objects by file name, and the figures that are only printed."""
    for name, data in loaded["files"].items():
        target = work / "corpus" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    index, indexed = write_index(loaded["files"], work, binary, "index", ["--filename-index"], loaded["all_read"])
    engine = {"searchd_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
              "bound_binary_sha256": (None if bound_binary is None
                                      else hashlib.sha256(bound_binary.read_bytes()).hexdigest())}
    records = {}
    for set_name, questions in loaded["sets"].items():
        for field in FIELDS:
            out, checked = ask(questions, index, field, binary, work, bound_binary)
            records[f"{set_name}-{field}.json"] = {
                "schema": SCHEMA, "set": set_name, "field": field, "top_k": public.TOP_K, "engine": engine,
                "judged_twice": loaded["judged_twice"], "units_checked": checked, "counts": counts_of(out),
                "questions": out}
    aside = {"files": len(loaded["files"]), "indexed": indexed}
    if "tamil" in loaded["sets"]:
        plain, _ = write_index(loaded["files"], work, binary, "index-plain", [], loaded["all_read"])
        aside["differ_without_names"] = differing_without_names(loaded["sets"]["tamil"], index, plain, binary, work)
    return records, aside


# ---------------------------------------------------------------- the command


def check_places(out: Path, names: list[str], work: Path, set_folder: Path | None) -> None:
    if out.exists() and not out.is_dir():
        raise Refused("--out is not a folder.")
    if any((out / name).exists() for name in names):
        raise Refused("A run file exists already in --out.")
    if work.exists():
        raise Refused("--work exists already.")
    for name, path in (("--out", out), ("--work", work)):
        if public.inside(path, ROOT):
            raise Refused(f"{name} lies inside the repository.")
        if set_folder is not None and public.inside(path, set_folder):
            raise Refused(f"{name} lies inside the set's folder.")
    if not out.parent.is_dir():
        raise Refused("The folder that --out stands in is not there.")


def parser() -> public.Parser:
    top = public.Parser(description="Write list-cut run files.", allow_abbrev=False)
    subs = top.add_subparsers(dest="command", required=True)
    for command in ("products", "tamil", "text"):
        sub = subs.add_parser(command, allow_abbrev=False)
        if command == "text":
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
        names = [f"{name}-{field}.json" for name in SET_NAMES[args.command] for field in FIELDS]
        check_places(out, names, work, set_folder)
        if not binary.is_file():
            raise Refused("--searchd is not a file.")
        if bound_binary is not None and not bound_binary.is_file():
            raise Refused("--bound-binary is not a file.")
        if args.command == "text":
            loaded = load_text(args.judgments)
        else:
            loaded = (load_products if args.command == "products" else load_tamil)(set_folder)
        work.mkdir(parents=True)
        records, aside = run(loaded, binary, work, bound_binary)
        out.mkdir(exist_ok=True)
        print(f"files {aside['files']}, indexed {aside['indexed']}")
        if "differ_without_names" in aside:
            print(f"questions whose content rows differ without file-name sections {aside['differ_without_names']}")
        for name, record in records.items():
            text = json.dumps(record, indent=1) + "\n"
            with (out / name).open("x", encoding="utf-8") as handle:
                handle.write(text)
            print(f"{name}: judged_twice {record['judged_twice']}")
            print("counts " + json.dumps(record["counts"]))
            print("units_checked " + json.dumps(record["units_checked"]))
            print(f"sha256 {sha256_hex(text)}")
    except Refused as refusal:
        print(f"list_cut_runs: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:  # a traceback or an OSError would show paths or text
        print(f"list_cut_runs: failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
