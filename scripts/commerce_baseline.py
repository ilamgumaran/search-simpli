#!/usr/bin/env python3
"""S9-T17: nDCG@10 of today's engine on every judged question of a product set.

The set is a folder with `product.csv`, `query.csv` and `label.csv`
(tab-separated, WANDS's form), given on the command line. Every product becomes
one file as `prepare_wands_smoke.py` renders it (one bounded passage), the
folder is indexed with `searchd index` and no option, and every question is
asked with `searchd evidence ... --top-k 10`. A second ask with `--top-k 11`
is made only to read the score at place 11, for the count of ties.

The measure (docs/commerce-baseline.md): gain 2^grade - 1 with Exact 2 and
Partial 1, a product without a judgement 0, a pair judged two ways takes the
higher grade, the ideal made from all judged products, the mean over every
question (one with no right product counts 0), and a 95 % interval from
resampling the questions.

`--out` must be new and outside the repository. It receives the rendered files,
the index, `result.json` (counts, digests and the number: nothing of a row, an
id or a question's words, and no path or time) and `per-question.json`, which
holds ids and lists and stays outside the repository. The screen shows
`result.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import prepare_wands_smoke as wands  # noqa: E402
from src.search_platform.evaluation import _ranked_relevance, normalized_dcg  # noqa: E402

SCHEMA = "commerce-baseline-v1"
GRADES = dict(wands.LABEL_GRADES, Irrelevant=0)
MAX_CHARS = 1_500  # prepare_wands_smoke.py's default
TOP_K = 10
SEED = 20261225
RESAMPLES = 10_000
FILES = ("product.csv", "query.csv", "label.csv")
REASONS = ("no_product_judged_right", "no_result", "a_question_word_is_unmatched",
           "right_products_not_in_the_first_ten")


class Refused(Exception):
    """A reason to stop. Its text never holds a row, an id or a question."""


def read_set(folder: Path) -> tuple[dict, dict, list, dict]:
    """(products by id, question texts by id, label rows, the three files' facts)."""
    facts = {}
    try:
        for name in FILES:
            data = (folder / name).read_bytes()
            facts[name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        product_rows, query_rows, labels = (wands._read_tsv(folder / name) for name in FILES)
        products = {row["product_id"]: row for row in product_rows}
        queries = {row["query_id"]: row["query"] for row in query_rows}
        labels = [(row["query_id"], row["product_id"], row["label"]) for row in labels]
    except (OSError, KeyError, UnicodeError):
        raise Refused("The product set cannot be read as expected.") from None
    if len(products) != len(product_rows) or len(queries) != len(query_rows):
        raise Refused("An id of the product set stands twice.")
    if not all(key.isdigit() for key in products) or not all(key.isdigit() for key in queries):
        raise Refused("An id of the product set is not a number.")
    for name, rows in zip(FILES, (product_rows, query_rows, labels)):
        facts[name]["rows"] = len(rows)
    return products, queries, labels, facts


def grade_pairs(labels: list, products: dict, queries: dict) -> tuple[dict, dict]:
    """(grade of each judged product of each question, counts about the labels).
    A pair judged two ways takes the higher grade, whatever the rows' order."""
    judged = {query: {} for query in queries}
    seen: dict[tuple, set] = {}
    by_label = Counter()
    for query, product, label in labels:
        if query not in queries or product not in products or label not in GRADES:
            raise Refused("A judgement names an unknown question, product or label.")
        by_label[label] += 1
        seen.setdefault((query, product), set()).add(label)
        judged[query][product] = max(GRADES[label], judged[query].get(product, 0))
    two_ways = [pair for pair, found in seen.items() if len(found) > 1]
    counts = {
        "by_label": dict(sorted(by_label.items())),
        "pairs": len(seen),
        "pairs_judged_two_ways": len(two_ways),
        "questions_with_such_a_pair": len({query for query, _ in two_ways}),
    }
    return judged, counts


def render(products: dict, corpus: Path) -> dict:
    """Write one file a product into the new folder `corpus`; what the bound cuts."""
    corpus.mkdir()
    longer = full = kept = 0
    for product in sorted(products, key=int):
        whole = wands._render_product(products[product], sys.maxsize)
        text = wands._render_product(products[product], MAX_CHARS)
        longer += text != whole
        full += len(whole) - 1
        kept += len(text) - 1
        with (corpus / wands._product_path(product)).open("x", encoding="utf-8") as handle:
            handle.write(text)
    return {"max_chars": MAX_CHARS, "products_longer": longer, "chars_whole": full, "chars_kept": kept}


class Searchd:
    def __init__(self, binary: Path):
        self.binary = binary
        try:
            self.sha256 = hashlib.sha256(binary.read_bytes()).hexdigest()
        except OSError:
            raise Refused("--searchd cannot be read.") from None

    def index(self, corpus: Path, index: Path) -> tuple[int, int, str]:
        """(files indexed, passages, the analyzer the indexer names)."""
        done = subprocess.run([str(self.binary), "index", str(corpus), "--out", str(index)],
                              capture_output=True, text=True)
        files = re.search(r" files_indexed=(\d+) ", done.stdout)
        documents = re.search(r" documents=(\d+) ", done.stdout)
        analyzer = re.search(r" analyzer=(\S+) ", done.stdout)
        if done.returncode != 0 or not files or not documents or not analyzer:
            raise Refused(f"searchd index failed (exit {done.returncode}).")
        return int(files.group(1)), int(documents.group(1)), analyzer.group(1)

    def ask(self, index: Path, question: str, top_k: int) -> tuple[list, list]:
        """(rows of (file, lexical score), codes of the warnings)."""
        done = subprocess.run([str(self.binary), "evidence", str(index), question, "--top-k", str(top_k), "--json"],
                              capture_output=True, text=True)
        if done.returncode != 0:
            raise Refused(f"A question was refused (exit {done.returncode}).")
        answer = json.loads(done.stdout)
        rows = [(row["path"], row["lexical_score"]) for row in answer["evidence"]]
        return rows, [warning["code"] for warning in answer.get("warnings", [])]


def measure(rows: list, judged: dict) -> tuple[float, list]:
    """(nDCG@10 of one list, the grade or None of each of its first ten).
    `judged` maps a file's name to its grade, over the whole set."""
    right = [{"path": path, "grade": grade} for path, grade in sorted(judged.items()) if grade > 0]
    ten = rows[:TOP_K]
    results = [{"citation": {"path": path}} for path, _ in ten]
    ranked, _ = _ranked_relevance(results, right, 2)
    value = normalized_dcg(ranked, [item["grade"] for item in right], TOP_K)
    return value, [judged.get(path) for path, _ in ten]


def reason_for_zero(judged: dict, rows: list, codes: list) -> str:
    if not any(judged.values()):
        return REASONS[0]
    if not rows:
        return REASONS[1]
    if "query_term_unmatched" in codes:
        return REASONS[2]
    return REASONS[3]


def mean(values: list) -> float:
    return math.fsum(values) / len(values)


def unjudged_spread(asked: list) -> dict:
    """How the results without a judgement lie over the questions. `asked` holds,
    for each question: its value, the grades or None of its first ten, and the
    value it would have if each None were Exact (the ideal then holds them too)."""
    groups = {"none": (0, 0), "one_to_four": (1, 4), "five_or_more": (5, TOP_K)}
    spread = {}
    for name, (low, high) in groups.items():
        values = [value for value, grades, _ in asked if low <= grades.count(None) <= high]
        spread[name] = {"questions": len(values), "mean": mean(values) if values else None}
    spread["questions_with_ten_of_ten"] = sum(grades.count(None) == TOP_K for _, grades, _ in asked)
    spread["zeros_with_no_judged_result"] = sum(
        value == 0.0 and grades.count(None) == len(grades) for value, grades, _ in asked)
    spread["questions_with_an_unjudged_first_result"] = sum(grades[:1] == [None] for _, grades, _ in asked)
    spread["mean_if_every_unjudged_result_were_exact"] = mean([if_exact for _, _, if_exact in asked])
    return spread


def interval(values: list, seed: int = SEED, resamples: int = RESAMPLES) -> tuple[float, float]:
    """The middle 95 % of the means of `resamples` draws of the questions with
    replacement: with 10,000, places 250 and 9,749 of the sorted means."""
    draw = random.Random(seed).randrange
    count = len(values)
    means = sorted(mean([values[draw(count)] for _ in range(count)]) for _ in range(resamples))
    cut = resamples * 25 // 1000
    return means[cut], means[resamples - 1 - cut]


def name_words(queries: dict, products: dict) -> dict:
    """How many questions hold a word that the files' names also hold (the names
    are `product-<number>.md`, and a name's words count in the engine)."""
    numbers = {int(product) for product in products}
    written = {wands._product_path(product)[len("product-"):-len(".md")] for product in products}
    counts = Counter()
    for text in queries.values():
        words = re.findall(r"[^\W_]+", text.lower())
        digits = [word for word in words if word.isascii() and word.isdigit()]
        found = {
            "product": "product" in words,
            "products": "products" in words,
            "a_number_as_a_name_writes_it": any(word in written for word in digits),
            "a_number_equal_to_a_file_number": any(int(word) in numbers for word in digits),
        }
        counts.update({key: int(value) for key, value in found.items()})
    return dict(counts)


def run(folder: Path, out: Path, engine, seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    folder, out = folder.resolve(), out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise Refused("--out lies inside the repository.")
    if out == folder or folder in out.parents:
        raise Refused("--out lies inside the set's folder.")
    if out.exists():
        raise Refused("--out exists already.")
    products, queries, labels, facts = read_set(folder)
    judged, label_counts = grade_pairs(labels, products, queries)
    out.mkdir()
    started = time.monotonic()
    preparation = render(products, out / "corpus")
    print(f"prepared in {time.monotonic() - started:.1f} s", file=sys.stderr)
    started = time.monotonic()
    files, documents, analyzer = engine.index(out / "corpus", out / "index")
    print(f"indexed in {time.monotonic() - started:.1f} s", file=sys.stderr)
    if files != len(products) or documents != len(products):
        raise Refused(f"The index holds {files} files and {documents} passages for {len(products)} products.")

    started = time.monotonic()
    per_question, asked, zeros = [], [], Counter({reason: 0 for reason in REASONS})
    results = unjudged = short = ties = 0
    for query in sorted(queries, key=int):
        rows, codes = engine.ask(out / "index", queries[query], TOP_K)
        longer, _ = engine.ask(out / "index", queries[query], TOP_K + 1)
        if longer[:TOP_K] != rows:
            raise Refused("The first ten differ between the two asks.")
        by_file = {wands._product_path(product): grade for product, grade in judged[query].items()}
        value, grades = measure(rows, by_file)
        exact = {path: GRADES["Exact"] for (path, _), grade in zip(rows, grades) if grade is None}
        asked.append((value, grades, measure(rows, {**by_file, **exact})[0]))
        tie = len(longer) > TOP_K and longer[TOP_K - 1][1] == longer[TOP_K][1]
        ties += tie
        results += len(grades)
        unjudged += grades.count(None)
        short += len(grades) < TOP_K
        reason = reason_for_zero(by_file, rows, codes) if value == 0.0 else None
        if reason:
            zeros[reason] += 1
        per_question.append({"query_id": query, "ndcg_at_10": value, "zero_reason": reason,
                             "tie_at_ten": tie, "warnings": codes,
                             "results": [[path, score, grade] for (path, score), grade in zip(rows, grades)]})
    print(f"asked in {time.monotonic() - started:.1f} s", file=sys.stderr)

    values = [item["ndcg_at_10"] for item in per_question]
    with_right = [item["ndcg_at_10"] for item in per_question if any(judged[item["query_id"]].values())]
    low, high = interval(values, seed, resamples)
    written = json.dumps(per_question, ensure_ascii=False, indent=1) + "\n"
    result = {
        "schema": SCHEMA,
        "data": facts,
        "labels": label_counts,
        "preparation": preparation,
        "engine": {"searchd_sha256": engine.sha256},
        "index": {"files": files, "passages": documents, "analyzer": analyzer},
        "ndcg_at_10": {
            "questions": len(values),
            "mean": mean(values),
            "interval_95": [low, high],
            "seed": seed,
            "resamples": resamples,
            "questions_with_a_right_product": len(with_right),
            "mean_over_those": mean(with_right) if with_right else None,
        },
        "zeros": {"questions": sum(zeros.values()), "by_reason": dict(zeros)},
        "first_ten": {"results": results, "without_a_judgement": unjudged,
                      "share": unjudged / results if results else None, "questions_with_fewer_than_ten": short,
                      "spread_of_those_without_a_judgement": unjudged_spread(asked)},
        "questions_with_equal_scores_at_places_10_and_11": ties,
        "questions_holding_a_word_of_a_file_name": name_words(queries, products),
        "per_question_sha256": hashlib.sha256(written.encode("utf-8")).hexdigest(),
    }
    (out / "per-question.json").write_text(written, encoding="utf-8")
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="nDCG@10 on every judged question of a product set.")
    parser.add_argument("dataset_dir", type=Path, help="folder with product.csv, query.csv, label.csv")
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="a new folder outside the repository")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--resamples", type=int, default=RESAMPLES)
    args = parser.parse_args(argv)
    try:
        if args.resamples < 40:
            raise Refused("--resamples must be at least 40.")
        result = run(args.dataset_dir, args.out, Searchd(args.searchd.resolve()), args.seed, args.resamples)
    except Refused as refusal:
        print(f"commerce_baseline: {refusal}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
