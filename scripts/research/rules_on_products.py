#!/usr/bin/env python3
"""S9-T18: what two of the engine's rules add on a product set, question by question.

The rules are misspellings (fuzzy-v1) and folding with verb forms (fold-groups-v3).
One engine answers every arm: the Python reference of this tree, on one index,
where `search` takes each rule away by an argument (`fuzzy=False`, `fold=""`).
No file of the engine is changed. `searchd` has no such switch; `--searchd` only
says how far its lists stand from the arm with every rule.

`half` asks the judged questions of half A of a set (a folder with `product.csv`,
`query.csv`, `label.csv`): a question's half is A when the first hex digit of the
SHA-256 of its id is 0 to 7. Half B is refused. `profile` asks the 47 questions of
the July profile as `prepare_wands_smoke.py` writes it, and no other suite (its
digest is held below); they are known and lie in both halves.

Preparation, measure and grades are `commerce_baseline.py`'s (S9-T17); `profile`
keeps the preparer's grades, as S9-T17's table of the 47 did.

For a comparison, a question's difference is its nDCG@10 with every rule less its
nDCG@10 without the rule, on the same index. A rule did something for a question
when, with every rule, the query got a near spelling (misspellings), a fold group
(folding), or either (both). Where it did nothing the two arms must give the same
rows with the same scores, or the run is refused.

`--out` must be new and outside the repository. It receives the rendered files,
`result.json` (counts, digests and figures: nothing of a row, an id or a
question's words, and no path or time) and `per-question.json`, which holds ids
and lists and stays outside the repository. The screen shows `result.json`; the
times go to the error stream.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import commerce_baseline as baseline  # noqa: E402
import prepare_wands_smoke as wands  # noqa: E402
from src.search_platform import core  # noqa: E402

Refused = baseline.Refused

SCHEMA = "rules-on-products-v1"
ARMS = {
    "all": {"fuzzy": True, "fold": "FAST"},
    "without_misspellings": {"fuzzy": False, "fold": "FAST"},
    "without_folding": {"fuzzy": True, "fold": ""},
    "without_both": {"fuzzy": False, "fold": ""},
}
COMPARISONS = {
    "misspellings": "without_misspellings",
    "folding_and_verb_forms": "without_folding",
    "both": "without_both",
}
HALF_A_DIGITS = "01234567"
SEED = 20261225
RESAMPLES = 10_000
# The July profile's judgments.json (10,000 products, 47 questions).
JULY_SUITE_SHA256 = "87d92eba064f9cc5df07c6e51e7f5f98c6bd13eaf86132543d06ed16d756ac42"


def half_of(question_id: str) -> str:
    digest = hashlib.sha256(question_id.encode("utf-8")).hexdigest()
    return "A" if digest[0] in HALF_A_DIGITS else "B"


def refuse_other_than_a(half: str) -> None:
    if half != "A":
        raise Refused("Only half A is asked here: half B is held for a confirming task.")


class Reference:
    """The Python reference on one index of a folder of rendered products."""

    def __init__(self, corpus: Path):
        self.index = core.build_index(corpus)
        self.passages = len(self.index["chunks"])

    def did(self, question: str) -> dict:
        """What the rules do to this query with every rule on, as `search` groups it."""
        terms = core.tokenize(question) + core._filename_tokenize(question)
        chunks = self.index["chunks"]
        roots = core._title_root_ids(self.index, None)
        folded = core._query_groups(chunks, chunks, terms, roots, None, fold="FAST", fuzzy=False)
        every = core._query_groups(chunks, chunks, terms, roots, None, fold="FAST", fuzzy=True)
        return {"misspellings": bool(set(every) - set(folded)),
                "folding_and_verb_forms": bool(folded),
                "both": bool(every)}

    def ask(self, question: str, fuzzy: bool, fold: str) -> list:
        """The first ten as rows of (file, lexical score)."""
        results = core.search(self.index, question, top_k=baseline.TOP_K, retrieval_mode="lexical",
                              fuzzy=fuzzy, fold=fold)
        return [(result["citation"]["path"], result["ranking"]["lexical"]["score"]) for result in results]


def evaluate(engine, questions: list, seconds: dict | None = None) -> list:
    """Every arm of every question. `questions` holds (id, text, grade by file)."""
    seconds = {} if seconds is None else seconds
    entries = []
    for question_id, text, by_file in questions:
        did = engine.did(text)
        arms = {}
        for name, switches in ARMS.items():
            started = time.monotonic()
            rows = engine.ask(text, switches["fuzzy"], switches["fold"])
            seconds[name] = seconds.get(name, 0.0) + time.monotonic() - started
            value, grades = baseline.measure(rows, by_file)
            arms[name] = {"ndcg_at_10": value,
                          "results": [[path, score, grade] for (path, score), grade in zip(rows, grades)]}
        for comparison, without in COMPARISONS.items():
            if not did[comparison] and arms["all"]["results"] != arms[without]["results"]:
                raise Refused(f"A question the rule did nothing for differs without it ({comparison}).")
        entries.append({"query_id": question_id, "did": did, "arms": arms})
    return entries


def movement(differences: list) -> dict:
    return {"questions": len(differences),
            "mean_difference": baseline.mean(differences) if differences else None,
            "rise": sum(value > 0 for value in differences),
            "fall": sum(value < 0 for value in differences),
            "stay": sum(value == 0 for value in differences)}


def summarize(entries: list, seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    """The arms' figures and, for each rule, the paired differences."""
    arms = {}
    for name in ARMS:
        values = [entry["arms"][name]["ndcg_at_10"] for entry in entries]
        grades = [row[2] for entry in entries for row in entry["arms"][name]["results"]]
        unjudged = sum(grade is None for grade in grades)
        arms[name] = {"questions": len(values), "mean": baseline.mean(values),
                      "zeros": sum(value == 0 for value in values), "results": len(grades),
                      "without_a_judgement": unjudged,
                      "share_without_a_judgement": unjudged / len(grades) if grades else None}
    comparisons = {}
    for comparison, without in COMPARISONS.items():
        differences = [entry["arms"]["all"]["ndcg_at_10"] - entry["arms"][without]["ndcg_at_10"]
                       for entry in entries]
        acted = [value for value, entry in zip(differences, entries) if entry["did"][comparison]]
        idle = [value for value, entry in zip(differences, entries) if not entry["did"][comparison]]
        if any(value != 0.0 for value in idle):
            raise Refused(f"A difference is not zero where the rule did nothing ({comparison}).")
        low, high = baseline.interval(differences, seed, resamples)
        comparisons[comparison] = dict(movement(differences), interval_95=[low, high],
                                       did_something=movement(acted), did_nothing=movement(idle))
    return {"seed": seed, "resamples": resamples, "arms": arms, "comparisons": comparisons}


def against_searchd(searchd, corpus: Path, index: Path, questions: list, entries: list) -> dict:
    """How far `searchd`'s first ten stand from the arm with every rule."""
    searchd.index(corpus, index)
    counts = {"same_list": 0, "same_products_in_another_order": 0, "other_products": 0,
              "questions_with_another_ndcg": 0}
    values = []
    for (_, text, by_file), entry in zip(questions, entries):
        rows, _ = searchd.ask(index, text, baseline.TOP_K)
        value, _ = baseline.measure(rows, by_file)
        values.append(value)
        theirs = [path for path, _ in rows]
        ours = [row[0] for row in entry["arms"]["all"]["results"]]
        kind = ("same_list" if theirs == ours else
                "same_products_in_another_order" if sorted(theirs) == sorted(ours) else "other_products")
        counts[kind] += 1
        counts["questions_with_another_ndcg"] += abs(value - entry["arms"]["all"]["ndcg_at_10"]) > 1e-12
    return dict(counts, searchd_sha256=searchd.sha256, searchd_mean=baseline.mean(values))


def new_out(out: Path, inputs: Path) -> Path:
    out = out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise Refused("--out lies inside the repository.")
    if out == inputs or inputs in out.parents:
        raise Refused("--out lies inside the input's folder.")
    if out.exists():
        raise Refused("--out exists already.")
    return out


def finish(out: Path, corpus: Path, head: dict, questions: list, engine, seed: int, resamples: int,
           searchd) -> dict:
    seconds: dict = {}
    started = time.monotonic()
    entries = evaluate(engine, questions, seconds)
    print(f"asked {len(questions)} questions in {time.monotonic() - started:.1f} s "
          + " ".join(f"{name}={value:.1f}" for name, value in seconds.items()), file=sys.stderr)
    written = json.dumps(entries, ensure_ascii=False, indent=1) + "\n"
    started = time.monotonic()
    result = dict(head, **summarize(entries, seed, resamples),
                  per_question_sha256=hashlib.sha256(written.encode("utf-8")).hexdigest())
    print(f"summarized in {time.monotonic() - started:.1f} s", file=sys.stderr)
    if searchd is not None:
        result["against_searchd"] = against_searchd(searchd, corpus, out / "index", questions, entries)
    (out / "per-question.json").write_text(written, encoding="utf-8")
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def reference_of(corpus: Path, products: int, engine) -> object:
    started = time.monotonic()
    built = engine(corpus)
    print(f"index built in {time.monotonic() - started:.1f} s", file=sys.stderr)
    if built.passages != products:
        raise Refused(f"The index holds {built.passages} passages for {products} products.")
    return built


def run_half(folder: Path, half: str, out: Path, seed: int = SEED, resamples: int = RESAMPLES,
             engine=Reference, searchd=None) -> dict:
    refuse_other_than_a(half)
    folder = folder.resolve()
    out = new_out(out, folder)
    products, queries, labels, facts = baseline.read_set(folder)
    judged, label_counts = baseline.grade_pairs(labels, products, queries)
    chosen = [query for query in sorted(queries, key=int) if half_of(query) == half]
    if not chosen:
        raise Refused("No question of the set is in half A.")
    questions = [(query, queries[query],
                  {wands._product_path(product): grade for product, grade in judged[query].items()})
                 for query in chosen]
    out.mkdir()
    started = time.monotonic()
    preparation = baseline.render(products, out / "corpus")
    print(f"prepared in {time.monotonic() - started:.1f} s", file=sys.stderr)
    built = reference_of(out / "corpus", len(products), engine)
    head = {"schema": SCHEMA, "half": half, "data": facts, "labels": label_counts,
            "preparation": preparation,
            "questions_of_the_set": len(queries), "questions_asked": len(questions),
            "questions_without_a_right_product": sum(not any(by.values()) for _, _, by in questions)}
    return finish(out, out / "corpus", head, questions, built, seed, resamples, searchd)


def run_profile(profile: Path, out: Path, seed: int = SEED, resamples: int = RESAMPLES,
                engine=Reference, searchd=None, suite_sha256: str = JULY_SUITE_SHA256) -> dict:
    profile = profile.resolve()
    out = new_out(out, profile)
    try:
        data = (profile / "judgments.json").read_bytes()
    except OSError:
        raise Refused("The profile's judgments.json cannot be read.") from None
    digest = hashlib.sha256(data).hexdigest()
    if digest != suite_sha256:
        raise Refused("The suite is not the July profile's: no other suite is asked here.")
    questions = [(item["id"], item["query"], {row["path"]: row["grade"] for row in item["relevant"]})
                 for item in json.loads(data)["queries"]]
    corpus = profile / "corpus"
    products = sum(1 for _ in corpus.glob("*.md"))
    out.mkdir()
    built = reference_of(corpus, products, engine)
    head = {"schema": SCHEMA, "half": None, "suite_sha256": digest, "products": products,
            "questions_asked": len(questions)}
    return finish(out, corpus, head, questions, built, seed, resamples, searchd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="nDCG@10 with and without two of the engine's rules.")
    modes = parser.add_subparsers(dest="mode", required=True)
    half = modes.add_parser("half", help="the questions of half A of a product set")
    half.add_argument("dataset_dir", type=Path, help="folder with product.csv, query.csv, label.csv")
    half.add_argument("--half", required=True, help="A; any other is refused")
    profile = modes.add_parser("profile", help="the 47 questions of the July profile")
    profile.add_argument("profile_dir", type=Path, help="folder with corpus/ and judgments.json")
    for one in (half, profile):
        one.add_argument("--out", type=Path, required=True, help="a new folder outside the repository")
        one.add_argument("--searchd", type=Path, help="also compare its lists with the arm with every rule")
    args = parser.parse_args(argv)
    try:
        searchd = baseline.Searchd(args.searchd.resolve()) if args.searchd else None
        if args.mode == "half":
            result = run_half(args.dataset_dir, args.half, args.out, searchd=searchd)
        else:
            result = run_profile(args.profile_dir, args.out, searchd=searchd)
    except Refused as refusal:
        print(f"rules_on_products: {refusal}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
