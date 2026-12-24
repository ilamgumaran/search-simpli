#!/usr/bin/env python3
"""Run `searchd` on a judged set and count what comes out (S9-T15).

    public_set_run.py --set DIR --searchd PATH --work DIR --out-json RUN.json [--fields content,both]

The set is a folder of pages as the public datasets server gives them:
`corpus-*.json`, `queries-*.json`, `qrels-*.json`, each an object with `rows`,
each row an object with `row`; a document and a question have `_id` and `text`,
a judgement has `query-id` and `corpus-id`. Every judgement counts as relevant.

`--work` must not exist and must lie outside the set's folder and outside the
repository. Each document becomes `doc-NNNNN.md`, NNNNN its 1-based place in
the sorted ids (the ids go into `ids.tsv` there, not into names); the index is
built with `searchd index --filename-index`, and each question is asked once a
field with `searchd evidence INDEX TEXT --search-field F --top-k 100` and
defaults otherwise. A question's ranked documents are its hits in order, each
file counted at its first hit.

The figures, for one question with judged documents R and ranked documents
d1, d2, ... (rel(i) is 1 when di is in R, else 0); each is then the mean over
the questions that have a judgement:

    DCG@10    = sum over i = 1..10 of rel(i) / log2(i + 1)
    IDCG@10   = sum over i = 1..min(|R|, 10) of 1 / log2(i + 1)
    nDCG@10   = DCG@10 / IDCG@10
    MRR@10    = 1 / (rank of the first relevant document) if that rank <= 10, else 0
    recall@K  = (relevant documents among the first K) / |R|, for K = 10 and 100

Counts: questions with no hit at all; questions whose first relevant document
stands first, within 10, within 100 (each count holds the ones before it), or
nowhere among the ranked documents.

The control is a plain BM25 of this script, not the published one: words are
split at white space and at Unicode's general category P, lower-cased, nothing
folded; k1 1.2, b 0.75, whole documents; a query word counts as often as it is
written; idf = ln(1 + (N - df + 0.5) / (df + 0.5)); a document holding none of
the words is not ranked; equal scores go by place; the first 100 are ranked.

Nothing printed or written to `--out-json` holds a word of a document or a
question, an id of the set, or the set's path: counts, places in the sorted
order and digests only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "public-set-run-v1"
KINDS = ("corpus", "queries", "qrels")
FIELDS = ("content", "filename", "both")
TOP_K = 100
K1 = 1.2
B = 0.75
REFUSED_LIMIT = 5
CALL_TIMEOUT_S = 600
CONTROL = "control (plain BM25)"
# Figures published on the set's page by its maker (HAKARI), not measured here.
PUBLISHED = {"BM25 (theirs)": {"ndcg@10": 0.293, "recall@100": 0.741},
             "small dense model (theirs)": {"ndcg@10": 0.642, "recall@100": 0.940},
             "the two joined (theirs)": {"ndcg@10": 0.455, "recall@100": 0.950}}


class Refused(Exception):
    """A sentence for the person; it never holds anything of the set."""


# ---------------------------------------------------------------- the set

def read_rows(folder: Path, kind: str) -> list[dict]:
    files = sorted(folder.glob(f"{kind}-*.json"))
    if not files:
        raise Refused(f"A file is missing: there is no {kind}-*.json.")
    rows, totals = [], set()
    for number, path in enumerate(files, 1):
        try:
            page = json.loads(path.read_text(encoding="utf-8"))
            for entry in page["rows"]:
                if entry.get("truncated_cells"):
                    raise Refused(f"A cell is marked as cut short in {kind} file {number}.")
                row = entry["row"]
                keys = ("query-id", "corpus-id") if kind == "qrels" else ("_id", "text")
                if not all(isinstance(row[key], str) for key in keys):
                    raise Refused(f"A value is not a string in {kind} file {number}.")
                rows.append(row)
            if "num_rows_total" in page:
                totals.add(page["num_rows_total"])
        except Refused:
            raise
        except Exception:
            raise Refused(f"A file does not have the expected shape: {kind} file {number}.") from None
    if totals and totals != {len(rows)}:
        raise Refused(f"A file is missing: the {kind} files hold {len(rows)} rows, not the number they give.")
    return rows


def by_id(rows: list[dict], kind: str) -> dict[str, str]:
    out = {}
    for row in rows:
        if row["_id"] in out:
            raise Refused(f"An id is double in the {kind} files.")
        out[row["_id"]] = row["text"]
    if not out:
        raise Refused(f"The {kind} files hold no row.")
    return out


def load_set(folder: Path) -> dict:
    documents = by_id(read_rows(folder, "corpus"), "corpus")
    questions = by_id(read_rows(folder, "queries"), "queries")
    judgements = read_rows(folder, "qrels")
    document_ids = sorted(documents)
    question_ids = sorted(questions)
    document_place = {key: n for n, key in enumerate(document_ids, 1)}
    question_place = {key: n for n, key in enumerate(question_ids, 1)}
    relevant: dict[int, set[int]] = {n: set() for n in range(1, len(question_ids) + 1)}
    for row in judgements:
        if row["query-id"] not in question_place:
            raise Refused("A judgement names a question id that is not there.")
        if row["corpus-id"] not in document_place:
            raise Refused("A judgement names a document id that is not there.")
        relevant[question_place[row["query-id"]]].add(document_place[row["corpus-id"]])
    if not any(relevant.values()):
        raise Refused("No question has a judgement.")
    pairs = sorted(f"{row['query-id']}\t{row['corpus-id']}" for row in judgements)
    return {"document_ids": document_ids, "question_ids": question_ids,
            "documents": [documents[k] for k in document_ids],
            "questions": [questions[k] for k in question_ids],
            "relevant": relevant, "judgements": len(judgements),
            "digests": {"documents": digest(document_ids), "questions": digest(question_ids),
                        "judgements": digest(pairs)}}


def digest(sorted_lines: list[str]) -> str:
    return hashlib.sha256("".join(line + "\n" for line in sorted_lines).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- figures

def first_hits(places: list[int]) -> list[int]:
    """The hits' documents in order, each counted at its first hit."""
    return list(dict.fromkeys(places))


def question_figures(ranked: list[int], relevant: set[int]) -> dict:
    ranks = [n for n, place in enumerate(ranked, 1) if place in relevant]
    first = ranks[0] if ranks else None
    dcg = sum(1 / math.log2(n + 1) for n in ranks if n <= 10)
    ideal = sum(1 / math.log2(n + 1) for n in range(1, min(len(relevant), 10) + 1))
    return {"ranked_documents": len(ranked), "relevant_ranks": ranks, "first_relevant_rank": first,
            "ndcg@10": dcg / ideal if ideal else None,
            "mrr@10": 1 / first if first is not None and first <= 10 else 0.0,
            "recall@10": sum(1 for n in ranks if n <= 10) / len(relevant) if relevant else None,
            "recall@100": sum(1 for n in ranks if n <= 100) / len(relevant) if relevant else None}


def figures(ranked_lists: list[list[int]], relevant: dict[int, set[int]]) -> dict:
    """The totals and the per-question rows; `ranked_lists[i]` answers question place i + 1."""
    rows = [dict(place=n, **question_figures(ranked, relevant[n])) for n, ranked in enumerate(ranked_lists, 1)]
    judged = [row for row in rows if relevant[row["place"]]]

    def within(k: int) -> int:
        return sum(1 for row in judged if row["first_relevant_rank"] is not None and row["first_relevant_rank"] <= k)

    totals = {key: sum(row[key] for row in judged) / len(judged)
              for key in ("ndcg@10", "mrr@10", "recall@10", "recall@100")}
    totals.update({"questions_judged": len(judged),
                   "no_hit": sum(1 for row in rows if not row["ranked_documents"]),
                   "first": within(1), "within_10": within(10), "within_100": within(100),
                   "nowhere": sum(1 for row in judged if row["first_relevant_rank"] is None)})
    per_question = [{k: row[k] for k in ("place", "ranked_documents", "relevant_ranks", "first_relevant_rank")}
                    for row in rows]
    return {"totals": totals, "questions": per_question}


# ---------------------------------------------------------------- the control

def words(text: str) -> list[str]:
    spaced = "".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    return [w.lower() for w in spaced.split()]


def bm25_scores(documents: list[str], question: str) -> dict[int, float]:
    """Score by document place, for the documents holding a word of the question."""
    counts = [Counter(words(text)) for text in documents]
    lengths = [sum(c.values()) for c in counts]
    average = sum(lengths) / len(lengths)
    scores: dict[int, float] = {}
    for word in words(question):
        holders = [i for i, c in enumerate(counts) if word in c]
        idf = math.log(1 + (len(counts) - len(holders) + 0.5) / (len(holders) + 0.5))
        for i in holders:
            tf = counts[i][word]
            norm = K1 * (1 - B + B * lengths[i] / average)
            scores[i + 1] = scores.get(i + 1, 0.0) + idf * tf * (K1 + 1) / (tf + norm)
    return scores


def bm25_rank(documents: list[str], question: str) -> list[int]:
    scores = bm25_scores(documents, question)
    return sorted(scores, key=lambda place: (-scores[place], place))[:TOP_K]


# ---------------------------------------------------------------- the engine

def question_args(index: Path, text: str, field: str) -> list[str]:
    return ["evidence", str(index), text, "--search-field", field, "--top-k", str(TOP_K)]


def document_name(place: int) -> str:
    return f"doc-{place:05d}.md"


def hit_places(envelope: dict, names: dict[str, int]) -> list[int]:
    """`both` and `filename` answer with `results`, each with a `citation`; `content` with `evidence`."""
    if "results" in envelope:
        paths = [r["citation"]["path"] for r in envelope["results"]]
    else:
        paths = [r["path"] for r in envelope["evidence"]]
    return [names[p] for p in paths]


def searchd(binary: Path, args: list[str], work: Path, stdin: bytes = b"") -> subprocess.CompletedProcess:
    return subprocess.run([str(binary), *args], input=stdin, capture_output=True, timeout=CALL_TIMEOUT_S, cwd=work)


def checked(done: subprocess.CompletedProcess, command: str, work: Path) -> bytes:
    """The answer, or a refusal that leaves the engine's own words in the work folder."""
    if done.returncode != 0:
        (work / f"{command}.stderr").write_bytes(done.stderr)
        raise Refused(f"searchd {command} exited {done.returncode}; its words are in the work folder.")
    return done.stdout


def engine_version(binary: Path, index: Path, work: Path) -> str:
    """Name and version as the engine's MCP server gives them (the contracts' version)."""
    request = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                          "clientInfo": {"name": "public-set-run", "version": "1"}}}
    out = checked(searchd(binary, ["mcp", str(index)], work, (json.dumps(request) + "\n").encode()), "mcp", work)
    info = json.loads(out.splitlines()[0])["result"]["serverInfo"]
    return f"{info['name']} {info['version']}"


def indexed_count(binary: Path, index: Path, work: Path) -> int:
    count, cursor = 0, None
    while True:
        args = ["list-files", str(index), "--json", "--page-size", "100"]
        if cursor:
            args += ["--cursor", cursor]
        page = json.loads(checked(searchd(binary, args, work), "list-files", work))
        count += sum(1 for f in page["files"] if f.get("status") == "indexed")
        cursor = page.get("next_cursor")
        if not cursor:
            return count


def inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def run(set_folder: Path, binary: Path, work: Path, fields: list[str]) -> dict:
    set_folder, binary, work = set_folder.resolve(), binary.resolve(), work.resolve()
    if work.exists():
        raise Refused("--work exists already.")
    if inside(work, set_folder):
        raise Refused("--work lies inside the set's folder.")
    if inside(work, ROOT):
        raise Refused("--work lies inside the repository.")
    if not binary.is_file():
        raise Refused("--searchd is not a file.")
    data = load_set(set_folder)

    corpus, index = work / "corpus", work / "index"
    corpus.mkdir(parents=True)
    names = {}
    for place, text in enumerate(data["documents"], 1):
        names[document_name(place)] = place
        (corpus / document_name(place)).write_bytes(text.encode("utf-8"))
    table = [f"document\t{n}\t{key}" for n, key in enumerate(data["document_ids"], 1)]
    table += [f"question\t{n}\t{key}" for n, key in enumerate(data["question_ids"], 1)]
    (work / "ids.tsv").write_text("\n".join(table) + "\n", encoding="utf-8")

    checked(searchd(binary, ["index", str(corpus), "--out", str(index), "--filename-index"], work), "index", work)
    indexed = indexed_count(binary, index, work)

    results, refused = {}, {}
    for field in fields:
        ranked_lists, refused[field] = [], 0
        for text in data["questions"]:
            done = searchd(binary, question_args(index, text, field), work) if "\0" not in text else None
            if done is None or done.returncode != 0:
                refused[field] += 1
                if refused[field] > REFUSED_LIMIT:
                    raise Refused(f"searchd refused more than {REFUSED_LIMIT} questions.")
                ranked_lists.append([])
                continue
            ranked_lists.append(first_hits(hit_places(json.loads(done.stdout), names)))
        results[field] = figures(ranked_lists, data["relevant"])
        results[field]["totals"]["refused"] = refused[field]
    results[CONTROL] = figures([bm25_rank(data["documents"], text) for text in data["questions"]], data["relevant"])
    results[CONTROL]["totals"]["refused"] = 0

    return {"schema": SCHEMA,
            "searchd_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            "engine_version": engine_version(binary, index, work),
            "documents": len(data["documents"]), "documents_indexed": indexed,
            "questions": len(data["questions"]), "judgements": data["judgements"],
            "digests": data["digests"], "top_k": TOP_K, "results": results, "published_by_others": PUBLISHED}


# ---------------------------------------------------------------- printing

ROWS = (("nDCG@10", "ndcg@10"), ("MRR@10", "mrr@10"), ("recall@10", "recall@10"), ("recall@100", "recall@100"),
        ("questions judged", "questions_judged"), ("questions with no hit", "no_hit"),
        ("questions refused", "refused"), ("first relevant: first", "first"),
        ("first relevant: within 10", "within_10"), ("first relevant: within 100", "within_100"),
        ("first relevant: nowhere", "nowhere"))


def report(result: dict) -> str:
    columns = list(result["results"])
    lines = [f"searchd sha256 {result['searchd_sha256']}",
             f"engine {result['engine_version']}",
             f"documents {result['documents']} (indexed {result['documents_indexed']}), "
             f"questions {result['questions']}, judgements {result['judgements']}"]
    lines += [f"sha256 of the sorted ids, {kind}: {value}" for kind, value in result["digests"].items()]
    lines += ["", "| figure | " + " | ".join(columns) + " |", "| --- |" + " ---: |" * len(columns)]
    for label, key in ROWS:
        values = [result["results"][c]["totals"][key] for c in columns]
        lines.append(f"| {label} | " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in values) + " |")
    lines += ["", "Published for this set by others, not measured here (nDCG@10 / recall@100):"]
    lines += [f"  {name}: {v['ndcg@10']:.3f} / {v['recall@100']:.3f}"
              for name, v in result["published_by_others"].items()]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's message can echo an argument, and an argument can be the set's path.
        self.print_usage(sys.stderr)
        raise SystemExit(2)


def main(argv=None) -> int:
    parser = Parser(description="Run searchd on a judged set and count what comes out.", allow_abbrev=False)
    parser.add_argument("--set", type=Path, required=True, dest="set_folder")
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--fields", default="content,both")
    args = parser.parse_args(argv)
    fields = args.fields.split(",")
    if not all(f in FIELDS for f in fields) or len(set(fields)) != len(fields):
        parser.error("fields")
    try:
        if args.out_json.exists():
            raise Refused("--out-json exists already.")
        if inside(args.out_json.resolve(), args.set_folder.resolve()):
            raise Refused("--out-json lies inside the set's folder.")
        result = run(args.set_folder, args.searchd, args.work, fields)
        with args.out_json.open("x", encoding="utf-8") as out:
            out.write(json.dumps(result, indent=1) + "\n")
        print(report(result))
    except Refused as refusal:
        print(f"public_set_run: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:  # a traceback or an OSError would show paths or text
        print(f"public_set_run: failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
