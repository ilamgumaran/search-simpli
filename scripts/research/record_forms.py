#!/usr/bin/env python3
"""S9-T19: how a product's record is cut, measured on the choosing half.

The set is a folder with `product.csv`, `query.csv` and `label.csv`, as
`commerce_baseline.py` reads it. Four forms of a product are each written as one
file a product, indexed with `searchd index` and no option, and the questions of
half A are asked with `searchd evidence ... --top-k 100`, the default field. The
engine is not changed. Half A is the questions whose id's SHA-256 begins with
0 to 7 (S8-T20's rule); a question of half B is never asked, and `--half B` is
refused.

The forms (docs/tasks/S9-T19.md, Report (Part 1)):

- `bounded`: the baseline's: `prepare_wands_smoke.py`'s line cut at 1,500
  characters, `.md`. It must give the values of `commerce_baseline.py`'s
  `per-question.json` (`--baseline`) again, to the last digit.
- `whole`: the same line without the bound, `.md`. One long line is one
  passage: the engine cuts no line.
- `passages`: the text of `whole`, broken at spaces into lines of at most 80
  characters, `.txt`, so that the engine cuts it into passages.
- `features-first`: `bounded` with the features before the description.

A list of passages becomes a list of products by taking out every later passage
of a product and filling from below (`first-holds`). The other rule, `stay`,
keeps them: a second passage of a product counts 0.

Beside the four forms, as a count only (ruling 15): the files of `passages`
are indexed once more with `--filename-index` and asked under
`--search-field both`, and each question's ten products are compared with those
of `first-holds`. No value of that list is worked.

`--out` must be new and outside the repository. It receives the files, the
indexes, `result.json` (counts, digests and figures, the same on two runs),
`costs.json` (times and sizes of this one run) and `per-question.json`, which
holds ids and lists and stays outside the repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import commerce_baseline as base  # noqa: E402
import prepare_wands_smoke as wands  # noqa: E402

SCHEMA = "record-forms-v1"
FORMS = ("bounded", "whole", "passages", "features-first")
SUFFIX = {"bounded": ".md", "whole": ".md", "passages": ".txt", "features-first": ".md"}
RULES = ("first-holds", "stay")
LINE_CHARS = 80
DEPTH = 100
TOP_K = base.TOP_K


def in_half_a(query_id: str) -> bool:
    """S8-T20's halves: the first hex digit of the SHA-256 of the id, 0 to 7."""
    return hashlib.sha256(query_id.encode("utf-8")).hexdigest()[0] in "01234567"


def lines_of(text: str) -> str:
    """`text` (one line of single-spaced words) broken at spaces into lines of
    at most LINE_CHARS characters. A word is never split: a longer one has a
    line to itself. Joined by spaces the lines give `text` again."""
    lines, held = [], ""
    for word in text.split(" "):
        joined = f"{held} {word}" if held else word
        if held and len(joined) > LINE_CHARS:
            lines.append(held)
            held = word
        else:
            held = joined
    lines.append(held)
    return "\n".join(lines)


def render(product: dict, form: str) -> str:
    """The text of one product's file in one form."""
    if form == "bounded":
        return wands._render_product(product, base.MAX_CHARS)
    if form == "whole":
        return wands._render_product(product, sys.maxsize)
    if form == "passages":
        return lines_of(wands._render_product(product, sys.maxsize)[:-1]) + "\n"
    if form == "features-first":
        # The preparer joins in a fixed order: render the two parts apart and
        # put them together again, then cut as the preparer cuts.
        head = dict(product, product_description="", product_features="")
        parts = [wands._render_product(head, sys.maxsize)[:-1]]
        for label, column in (("Features", "product_features"), ("Description", "product_description")):
            if product.get(column, "").strip():
                parts.append(f"{label}: {wands._clean(product[column])}")
        text = " | ".join(part for part in parts if part)
        if len(text) > base.MAX_CHARS:
            text = text[: base.MAX_CHARS - 1].rstrip() + "…"
        return text + "\n"
    raise base.Refused("Unknown form.")


def file_name(product: str, form: str) -> str:
    return wands._product_path(product)[: -len(".md")] + SUFFIX[form]


def as_judged(path: str) -> str:
    """A result's file under the one name the judgements are kept by."""
    return path[: path.rindex(".")] + ".md"


def first_holds(rows: list) -> list:
    """The rows without every later passage of a product already in them."""
    seen, kept = set(), []
    for path, score in rows:
        if path not in seen:
            seen.add(path)
            kept.append((path, score))
    return kept


def one_question(rows: list, judged: dict, depth: int) -> dict:
    """The marks of one question in one form. `rows` are (judged name, score)
    of passages, in the engine's order, at most `depth` of them."""
    products = first_holds(rows)
    if len(products) < TOP_K and len(rows) >= depth:
        raise base.Refused("The list asked for is too short to give ten products.")
    ten, raw = products[:TOP_K], rows[:TOP_K]
    value, grades = base.measure(ten, judged)
    stay, _ = base.measure(raw, judged)
    # The unjudged taken out, the judged below them moving up.
    condensed = [row for row in products if row[0] in judged]
    return {
        "first-holds": value,
        "stay": stay,
        "second_passages": len(raw) - len({path for path, _ in raw}),
        "unjudged": grades.count(None),
        "unjudged_stay": sum(path not in judged for path, _ in raw),
        "results": len(ten),
        "without_unjudged": base.measure(condensed[:TOP_K], judged)[0],
        "without_unjudged_short": len(condensed) < TOP_K,
        "ten": [[path, score] for path, score in ten],
    }


def against(values: list, reference: list, seed: int, resamples: int) -> dict:
    """The paired differences, form less baseline, question by question."""
    differences = [value - other for value, other in zip(values, reference)]
    low, high = base.interval(differences, seed, resamples)
    return {
        "mean": base.mean(values),
        "mean_difference": base.mean(differences),
        "interval_95": [low, high],
        "rise": sum(d > 0 for d in differences),
        "fall": sum(d < 0 for d in differences),
        "stay": sum(d == 0 for d in differences),
    }


def marks(asked: dict, seed: int, resamples: int) -> dict:
    """The figures of every form from `asked` (form -> one_question's, in the
    questions' order)."""
    reference = asked[FORMS[0]]
    out = {}
    for form, questions in asked.items():
        column = lambda name: [item[name] for item in questions]  # noqa: E731
        compared = {name: against(column(name), [item[name] for item in reference], seed, resamples)
                    for name in (*RULES, "without_unjudged")}
        second = column("second_passages")
        out[form] = {
            "ndcg_at_10": compared["first-holds"],
            "ndcg_at_10_if_second_passages_stay": compared["stay"],
            "ndcg_at_10_without_the_unjudged": dict(
                compared["without_unjudged"],
                questions_with_fewer_than_ten_judged=sum(column("without_unjudged_short"))),
            "second_passages_in_the_first_ten": {"results": sum(second), "questions": sum(n > 0 for n in second)},
            "unjudged_in_the_first_ten": {"results": sum(column("results")), "unjudged": sum(column("unjudged")),
                                          "unjudged_if_second_passages_stay": sum(column("unjudged_stay"))},
        }
    return out


def read_baseline(path: Path) -> dict:
    """{query id: (value, [[file, score]])} of `commerce_baseline.py`'s
    per-question file, the questions of half A only."""
    try:
        data = path.read_bytes()
        found = {item["query_id"]: (item["ndcg_at_10"], [[row[0], row[1]] for row in item["results"]])
                 for item in json.loads(data) if in_half_a(item["query_id"])}
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        raise base.Refused("--baseline cannot be read as expected.") from None
    return found


def check_baseline(reference: dict, order: list, asked: list) -> None:
    if set(reference) != set(order):
        raise base.Refused("The baseline's file holds other questions of half A.")
    differing = sum(reference[query] != (item["first-holds"], item["ten"]) for query, item in zip(order, asked))
    if differing:
        raise base.Refused(f"The baseline is not reproduced: {differing} questions differ.")


class Searchd(base.Searchd):
    """The baseline's calls, and the two of ruling 15."""

    def index_with_names(self, corpus: Path, index: Path) -> int:
        """Files indexed with `--filename-index`."""
        done = subprocess.run([str(self.binary), "index", str(corpus), "--out", str(index), "--filename-index"],
                              capture_output=True, text=True)
        files = re.search(r" files_indexed=(\d+) ", done.stdout)
        if done.returncode != 0 or not files:
            raise base.Refused(f"searchd index failed (exit {done.returncode}).")
        return int(files.group(1))

    def ask_both(self, index: Path, question: str, top_k: int) -> list:
        """The files of the results under `--search-field both`, in order."""
        done = subprocess.run([str(self.binary), "evidence", str(index), question, "--top-k", str(top_k),
                               "--search-field", "both", "--json"], capture_output=True, text=True)
        if done.returncode != 0:
            raise base.Refused(f"A question was refused (exit {done.returncode}).")
        return [row["citation"]["path"] for row in json.loads(done.stdout)["results"]]


def compare_tens(first: list, other: list) -> str:
    if first == other:
        return "same_ten_same_order"
    return "same_ten_another_order" if sorted(first) == sorted(other) else "differ"


def count_both(engine, corpus: Path, index: Path, order: list, queries: dict, asked: list, depth: int) -> dict:
    """Ruling 15: how the ten products under `both` stand to those of
    `first-holds`, question by question. Counts only."""
    if engine.index_with_names(corpus, index) != len(list(corpus.iterdir())):
        raise base.Refused("The index with file names holds another number of files.")
    counts = {"questions": len(order), "same_ten_same_order": 0, "same_ten_another_order": 0, "differ": 0}
    for query, item in zip(order, asked):
        if not in_half_a(query):
            raise base.Refused("A question of half B was about to be asked.")
        found = [as_judged(path) for path in engine.ask_both(index, queries[query], depth)]
        counts[compare_tens([path for path, _ in item["ten"]], first_holds_paths(found)[:TOP_K])] += 1
    return counts


def first_holds_paths(paths: list) -> list:
    """`both` gives one result a file; a file twice would be a fault."""
    if len(set(paths)) != len(paths):
        raise base.Refused("The list under both holds a product twice.")
    return paths


def folder_bytes(folder: Path) -> int:
    return sum(path.stat().st_size for path in folder.rglob("*") if path.is_file())


def run(folder: Path, out: Path, engine, baseline: Path, half: str = "A", seed: int = base.SEED,
        resamples: int = base.RESAMPLES, depth: int = DEPTH) -> dict:
    if half != "A":
        raise base.Refused("Only half A is measured. Half B is kept for judging a change.")
    folder, out = folder.resolve(), out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise base.Refused("--out lies inside the repository.")
    if out == folder or folder in out.parents:
        raise base.Refused("--out lies inside the set's folder.")
    if out.exists():
        raise base.Refused("--out exists already.")
    reference = read_baseline(baseline)
    products, queries, labels, facts = base.read_set(folder)
    judged, _ = base.grade_pairs(labels, products, queries)
    order = [query for query in sorted(queries, key=int) if in_half_a(query)]
    if not order:
        raise base.Refused("The set holds no question of half A.")
    by_file = {query: {wands._product_path(product): grade for product, grade in judged[query].items()}
               for query in order}
    out.mkdir()

    asked, facts_of_forms, costs = {}, {}, {}
    for form in FORMS:  # the baseline's first, so that a difference stops the run early
        corpus, index = out / f"corpus-{form}", out / f"index-{form}"
        corpus.mkdir()
        chars = 0
        for product in sorted(products, key=int):
            text = render(products[product], form)
            chars += len(text) - 1
            with (corpus / file_name(product, form)).open("x", encoding="utf-8") as handle:
                handle.write(text)
        started = time.monotonic()
        files, passages, analyzer = engine.index(corpus, index)
        indexed = time.monotonic() - started
        if files != len(products):
            raise base.Refused(f"The index holds {files} files for {len(products)} products.")
        started = time.monotonic()
        questions = []
        for query in order:
            if not in_half_a(query):
                raise base.Refused("A question of half B was about to be asked.")
            rows, _ = engine.ask(index, queries[query], depth)
            questions.append(one_question([(as_judged(path), score) for path, score in rows],
                                          by_file[query], depth))
        costs[form] = {"index_seconds": indexed, "ask_seconds": time.monotonic() - started,
                       "index_bytes": folder_bytes(index), "corpus_bytes": folder_bytes(corpus)}
        print(f"{form}: indexed in {indexed:.1f} s, asked in {costs[form]['ask_seconds']:.1f} s", file=sys.stderr)
        asked[form] = questions
        facts_of_forms[form] = {"chars": chars, "files": files, "passages": passages, "analyzer": analyzer}
        if form == FORMS[0]:
            check_baseline(reference, order, questions)

    started = time.monotonic()
    both = count_both(engine, out / "corpus-passages", out / "index-passages-names", order, queries,
                      asked["passages"], depth)
    costs["both_count"] = {"seconds": time.monotonic() - started,
                           "index_bytes": folder_bytes(out / "index-passages-names")}

    figures = marks(asked, seed, resamples)
    per_question = [dict(query_id=query, **{form: asked[form][place] for form in FORMS})
                    for place, query in enumerate(order)]
    written = json.dumps(per_question, ensure_ascii=False, indent=1) + "\n"
    result = {
        "schema": SCHEMA,
        "data": facts,
        "engine": {"searchd_sha256": engine.sha256},
        "half": {"name": half, "questions": len(order), "questions_in_the_set": len(queries)},
        "depth_asked": depth,
        "seed": seed,
        "resamples": resamples,
        "baseline_reproduced_questions": len(order),
        "passages_under_search_field_both_against_first_holds": both,
        "forms": {form: dict(facts_of_forms[form], **figures[form]) for form in FORMS},
        "per_question_sha256": hashlib.sha256(written.encode("utf-8")).hexdigest(),
    }
    (out / "per-question.json").write_text(written, encoding="utf-8")
    (out / "costs.json").write_text(json.dumps(costs, indent=2) + "\n", encoding="utf-8")
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Four forms of a product's record, on half A of the questions.")
    parser.add_argument("dataset_dir", type=Path, help="folder with product.csv, query.csv, label.csv")
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True,
                        help="per-question.json of a run of commerce_baseline.py")
    parser.add_argument("--out", type=Path, required=True, help="a new folder outside the repository")
    parser.add_argument("--half", default="A", help="A; anything else is refused")
    parser.add_argument("--seed", type=int, default=base.SEED)
    parser.add_argument("--resamples", type=int, default=base.RESAMPLES)
    args = parser.parse_args(argv)
    try:
        if args.resamples < 40:
            raise base.Refused("--resamples must be at least 40.")
        result = run(args.dataset_dir, args.out, Searchd(args.searchd.resolve()), args.baseline,
                     args.half, args.seed, args.resamples)
    except base.Refused as refusal:
        print(f"record_forms: {refusal}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
