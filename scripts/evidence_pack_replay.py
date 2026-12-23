#!/usr/bin/env python3
"""Compare whole-passage packing strategies on the real S7 tuning retrievals.

Offline and tuning only. No model, runtime feature, or held-out run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import local_context_score as score


BUDGETS = (2048, 4096, 6000)
POLICIES = ("prefix", "backfill", "dedup_backfill")
TOP_K = 10
LARGER, SMALLER = 6000, 4096


def pack(units: list[dict], budget: int, policy: str) -> list[dict]:
    """Never change a passage or its citation; preserve order among selected units."""
    if policy not in POLICIES or budget < 0:
        raise ValueError("invalid packing policy or budget")
    if policy == "prefix":
        return score.within_budget(units, budget)
    seen = set()
    selected = []
    remaining = budget
    for unit in units:
        if unit["bytes"] > remaining:
            continue
        if policy == "dedup_backfill":
            # Keep identical text from different locations: two sources may both matter.
            key = tuple(unit.get(k) for k in ("path", "start_line", "end_line", "line", "text", "truncated"))
            if key in seen:
                continue
            seen.add(key)
        selected.append(unit)
        remaining -= unit["bytes"]
    return selected


def measure(case: dict, units: list[dict]) -> dict:
    op = case["request"]["op"]
    exact = case["id"] in score.NORMALIZATION_CASES
    held = sum(score.part_held(part, units, op, exact=exact) for part in case["parts"])
    return {
        "required_parts_found": held,
        "complete_evidence": bool(case["parts"]) and held == len(case["parts"]),
        "forbidden_support": score.cited_forbidden(case, units, exact=exact)
        or score.cited_not_filterable(case, units),
        "negative_with_passages": case["negative"] and bool(units),
        "passages": len(units),
        "content_bytes": sum(u["bytes"] for u in units),
    }


def summarize(rows: list[tuple[dict, dict | None]]) -> dict:
    report = {}
    for budget in BUDGETS:
        scores = {}
        for policy in POLICIES:
            scores[policy] = [
                measure(case, pack(answer["units"], budget, policy))
                for case, answer in rows if answer is not None and not answer.get("error")
            ]
        baseline = scores["prefix"]
        report[str(budget)] = {}
        for policy, values in scores.items():
            sums = {key: sum(v[key] for v in values) for key in
                    ("required_parts_found", "complete_evidence", "forbidden_support",
                     "negative_with_passages", "passages", "content_bytes")}
            pairs = list(zip(baseline, values))
            sums["complete_gains_vs_prefix"] = sum(
                not a["complete_evidence"] and b["complete_evidence"] for a, b in pairs)
            sums["complete_losses_vs_prefix"] = sum(
                a["complete_evidence"] and not b["complete_evidence"] for a, b in pairs)
            sums["new_forbidden_vs_prefix"] = sum(
                not a["forbidden_support"] and b["forbidden_support"] for a, b in pairs)
            sums["new_negatives_with_passages_vs_prefix"] = sum(
                not a["negative_with_passages"] and b["negative_with_passages"] for a, b in pairs)
            report[str(budget)][policy] = sums
    return report


def paired_prefix(rows: list[tuple[dict, dict | None]]) -> dict:
    """Compare two budgets case by case on one retrieval: each answer's units are packed twice, by prefix.

    A measurement, not a gate. The design is pull request 31's, corrected as its review set. The packs are
    nested (the smaller is always a prefix of the larger), so nothing can be gained at the smaller budget:
    "only at the smaller" and "forbidden support added" are zero by construction, and the block says what
    the aggregates of `budgets` already imply, case by case. Only tuning cases may be compared; ids only."""
    result = {"larger_bytes": LARGER, "smaller_bytes": SMALLER, "paired_cases": 0,
              "complete_at_both": 0, "complete_at_neither": 0,
              "complete_only_at_larger": 0, "complete_only_at_smaller": 0,
              "lost_required_parts": 0, "forbidden_support_dropped": 0,
              "forbidden_support_added": 0, "changed_cases": []}
    for case, answer in rows:
        if case["split"] != "tuning":
            raise ValueError("only tuning cases may be compared")
        if answer is None or answer.get("error"):
            continue
        result["paired_cases"] += 1
        old, new = (measure(case, pack(answer["units"], budget, "prefix")) for budget in (LARGER, SMALLER))
        lost = old["required_parts_found"] - new["required_parts_found"]
        cell = {(True, True): "complete_at_both", (False, False): "complete_at_neither",
                (True, False): "complete_only_at_larger", (False, True): "complete_only_at_smaller"}
        result[cell[(old["complete_evidence"], new["complete_evidence"])]] += 1
        result["lost_required_parts"] += lost
        result["forbidden_support_dropped"] += old["forbidden_support"] and not new["forbidden_support"]
        result["forbidden_support_added"] += not old["forbidden_support"] and new["forbidden_support"]
        if (lost or old["complete_evidence"] != new["complete_evidence"]
                or old["forbidden_support"] != new["forbidden_support"]
                or old["negative_with_passages"] != new["negative_with_passages"]):
            result["changed_cases"].append({
                "id": case["id"], "required_parts_lost": lost,
                "complete": [old["complete_evidence"], new["complete_evidence"]],
                "forbidden_support": [old["forbidden_support"], new["forbidden_support"]],
                "negative_with_passages": [old["negative_with_passages"], new["negative_with_passages"]],
            })
    return result


def replay(binary: Path, scratch: Path) -> dict:
    binary = binary.resolve(strict=True)
    fixture = score.DEFAULT_CASES
    doc = json.loads(fixture.read_text(encoding="utf-8"))
    if doc.get("schema") != score.CASES_SCHEMA:
        raise ValueError("unexpected local-context case schema")
    cases = [c for c in score.mark_seen(doc["cases"]) if c["split"] == "tuning"]
    scratch = scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    if any(scratch.iterdir()):
        raise ValueError("--scratch must be empty or absent")
    folder, index, changes = (scratch / name for name in ("folder", "index", "changes.json"))
    plan = score.gen.build_plan()
    score.check_file_scopes(cases, plan.mtimes)
    try:
        written = score.gen.write_corpus(folder)
        digest = score.gen.corpus_digest(written.plan)
        if digest != doc["folder"]["folder_sha256"]:
            raise ValueError("generated corpus does not match fixture")
        score.write_changes(plan, folder, changes)
        score.run(binary, ["apply", str(index), "--changes", str(changes),
                           "--allow-file-reads", "--filename-index"], scratch)
        reader = score.FolderReader(folder, plan.mtimes)
        ctx = {"folder": folder, "scratch": scratch, "top_k": TOP_K, "field": None}
        surfaces = {}
        for surface in ("direct", "index"):
            asked = [(c, score.plan_request(surface, c["request"], "asked")) for c in cases]
            if surface == "index":
                root = score.APPLY_ROOT + "/"
                calls = [score.tool_call(c, rp, root, ctx) for c, rp in asked if rp["expressible"]]
                responses = iter(score.serve_batch(binary, index, calls, scratch))
            rows = []
            checked = invalid = 0
            for case, rp in asked:
                answer = None
                if rp["expressible"]:
                    answer = (score.ask(binary, case, rp, ctx) if surface == "direct"
                              else score.answer_from_tool(case, next(responses), root))
                    n, failures = score.count_citations(answer, reader, {})
                    checked += n
                    invalid += len(failures)
                rows.append((case, answer))
            surfaces[surface] = {
                "tuning_cases": len(rows),
                "cases_with_required_parts": sum(bool(c["parts"]) for c, _ in rows),
                "required_parts_total": sum(len(c["parts"]) for c, _ in rows),
                "paired_cases": sum(a is not None and not a.get("error") for _, a in rows),
                "not_expressible": sum(a is None for _, a in rows),
                "request_errors": sum(bool(a and a.get("error")) for _, a in rows),
                "citations_checked": checked,
                "citations_invalid": invalid,
                "budgets": summarize(rows),
                "paired_prefix": paired_prefix(rows),
            }
    finally:
        if folder.is_dir():
            score.gen.restore_permissions(folder)
    return {
        "schema": "evidence-pack-replay-v2",
        "fixture_sha256": score.sha256_file(fixture),
        "corpus_sha256": digest,
        "searchd_sha256": score.sha256_file(binary),
        "top_k": TOP_K,
        "request_mode": "as asked",
        "surfaces": surfaces,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True, help="empty scratch directory")
    args = parser.parse_args(argv)
    try:
        report = replay(args.searchd, args.scratch)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"evidence pack replay: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return int(any(s["citations_invalid"] or s["request_errors"] for s in report["surfaces"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
