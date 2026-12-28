#!/usr/bin/env python3
"""The first try of the reader harness (HYP-10): the cases marked `tuning` of D-LOCAL, two passes. See
docs/reader-harness.md.

    reader_try.py --searchd PATH --engine-commit HASH [--port 18471]

READER_MODEL, READER_SERVER and READER_ROOT name the model file, the runtime's llama-server and the folder that gets
everything the run writes; READER_SERVER_ARCHIVE (optional) the runtime's archive, whose digest is then checked. The
cases marked `held_out` are not asked and nothing of them is printed. Exit 0: the try ran; 1: it did not run to its end
(a check before anything counts failed, the runtime is gone, or something it needs is not there), and no figure is
printed."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import gen_local_context_corpus as gen  # noqa: E402
import local_context_cases as cases_mod  # noqa: E402
import local_context_score as scorer  # noqa: E402

import reader_arms as arms  # noqa: E402
import reader_checks as checks  # noqa: E402
import reader_judge as judge  # noqa: E402
import reader_page as page_mod  # noqa: E402
import reader_report as report  # noqa: E402
import reader_run as run  # noqa: E402
import reader_runtime as runtime  # noqa: E402

TOP_K = 10


def inside_a_repository(folder: Path) -> bool:
    """Inside this repository's tree, or inside any checkout (a folder above holds `.git`)."""
    folder = folder.resolve()
    return folder == page_mod.ROOT or page_mod.ROOT in folder.parents \
        or any((p / ".git").exists() for p in [folder, *folder.parents])


def tuning_cases(document: dict) -> list:
    """The cases marked `tuning` by the repository's rule. The others are dropped here and reach nothing else."""
    split = cases_mod.split_of(document["cases"])
    return [c for c in document["cases"] if split[c["id"]] == "tuning"]


def environment(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit("set %s (see docs/reader-harness.md)" % name)
    return value


def page_commit() -> str:
    done = subprocess.run(["git", "-C", str(page_mod.ROOT), "log", "-1", "--format=%H", "--",
                           str(page_mod.PAGE.relative_to(page_mod.ROOT))], capture_output=True, text=True, timeout=60)
    return done.stdout.strip() or "unknown"


def today_answers(searchd: Path, cases: list, work: Path, plan) -> tuple:
    """Case id -> the engine's units (all of them), from an index of the whole folder fed by `apply`, asked through
    one `serve` with the case's request as the scorer sends it on its surface `index`, nearest today. The two
    unreadable files are readable again when this returns."""
    folder, index = work / "folder", work / "index"
    try:
        gen.write_corpus(folder)
        changes = work / "changes.json"
        scorer.write_changes(plan, folder, changes)
        scorer.run(searchd, ["apply", str(index), "--changes", str(changes), "--allow-file-reads", "--filename-index"],
                   work)
        root_prefix = scorer.APPLY_ROOT + "/"
        ctx = {"top_k": TOP_K, "field": None}
        calls = [scorer.tool_call(c, scorer.plan_request("index", c["request"], "nearest"), root_prefix, ctx)
                 for c in cases]
        responses = scorer.serve_batch(searchd, index, calls, work)
        units = {}
        for case, response in zip(cases, responses):
            answer = scorer.answer_from_tool(case, response, root_prefix)
            if answer["error"]:
                raise SystemExit("%s: the engine answered with an error (%s)" % (case["id"], answer["error"]))
            units[case["id"]] = answer["units"]
    finally:
        gen.restore_permissions(folder)
    return units, folder


def reader_of(folder: Path):
    cache = {}

    def lines(path: str) -> list:
        if path not in cache:
            cache[path] = cases_mod.split_lines((folder / path).read_bytes().decode("utf-8", "replace"))
        return cache[path]

    return lines


def handle_signals() -> None:
    """`SIGTERM` and `SIGHUP` end the run by way of the `finally` that stops the runtime."""
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, lambda n, _: sys.exit(128 + n))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="The first try of the reader harness.")
    parser.add_argument("--searchd", required=True, type=Path)
    parser.add_argument("--engine-commit", required=True, help="the commit searchd was built from")
    parser.add_argument("--port", type=int, default=18471)
    args = parser.parse_args(argv)
    handle_signals()

    model, server, root = (environment(n) for n in ("READER_MODEL", "READER_SERVER", "READER_ROOT"))
    archive = os.environ.get("READER_SERVER_ARCHIVE")
    if inside_a_repository(Path(root)):
        raise SystemExit("READER_ROOT must lie outside every repository")
    work = Path(root).resolve() / time.strftime("try-%Y%m%dT%H%M%SZ", time.gmtime())
    work.mkdir(parents=True)
    results: dict = {}
    try:
        return the_try(args, work, results, model, server, archive)
    except (OSError, subprocess.SubprocessError, runtime.CallError, SystemExit) as error:
        if isinstance(error, SystemExit) and not isinstance(error.code, str):
            raise  # a signal's exit status; a message is the scorer's way of saying that the engine failed
        line = "%s: %s" % (type(error).__name__, " ".join(str(error).split()))
        results["the try ran to its end"] = [line]
        write_checks(work, results)
        print("reader try stopped: %s" % line, file=sys.stderr)
        return 1


def the_try(args, work: Path, results: dict, model: str, server: str, archive) -> int:
    searchd = args.searchd.resolve()
    started = time.monotonic()

    page = page_mod.read_page()
    digests = page_mod.check_constants(page)
    if scorer.sha256_file(Path(model)) != page_mod.MODEL_SHA256:
        digests.append("the model's digest is not the page's")
    if archive and scorer.sha256_file(Path(archive)) != page_mod.ARCHIVE_SHA256:
        digests.append("the archive's digest is not the page's")
    if args.engine_commit != page_mod.ENGINE_COMMIT:
        digests.append("the engine commit is not the page's")
    results["1 digests"] = digests
    notes = {} if archive else {"1 digests": "model: yes; archive: not checked"}
    facts_of_page = page_mod.accepted_answers(page)

    cases = tuning_cases(json.loads(cases_mod.CASES_PATH.read_text(encoding="utf-8")))
    with_parts = [c for c in cases if c["parts"]]
    results["3 prompts and examples"] = checks.prompt_digests() + checks.judge_examples(page)
    if set(facts_of_page) != {c["id"] for c in with_parts}:
        results["3 prompts and examples"].append("the table of accepted answers does not name the cases with an answer")
    if results["1 digests"] or results["3 prompts and examples"]:
        return finish(work, results, None, notes)

    plan = gen.build_plan()
    units_of, folder = today_answers(searchd, cases, work, plan)
    read_lines = reader_of(folder)

    truth, passages_of, info = {}, {}, {}
    for case in cases:
        cid = case["id"]
        facts, wrong = facts_of_page.get(cid, ([], []))
        truth[cid] = (facts, judge.fact_places(case["parts"], len(facts)) if facts else [], wrong)
        passages_of[(cid, "alone")] = []
        passages_of[(cid, "today")] = arms.today_passages(units_of[cid])
        if case["parts"]:
            passages_of[(cid, "right")] = arms.right_passages(case["parts"], read_lines)
        group = "nothing" if not case["parts"] else (
            "unreadable" if scorer.part_in_unsearchable(case) else "readable")
        info[cid] = {"group": group, "family": case["family"],
                     "held": checks.complete(case, passages_of[(cid, "today")]) if case["parts"] else None,
                     "marked_bytes": sum(len(p.text.encode("utf-8")) for p in passages_of.get((cid, "right"), [])),
                     "sort": "a word is missing (negative)" if case["negative"] else "name fits, fact missing (silent)"}
    right_of = {cid: p for (cid, arm), p in passages_of.items() if arm == "right"}

    results["4 marked lines read back"] = checks.marked_lines(
        with_parts, read_lines, lambda path, a, b: cases_mod.read_range(path, a, b, plan.files), right_of)
    # the scorer itself, on the tuning cases only, with the same searchd
    ids = {c["id"] for c in cases}
    scored = scorer.score(searchd, cases_mod.CASES_PATH, work / "scorer", TOP_K, "reader try",
                          case_filter=lambda c: c["id"] in ids)
    theirs = {r["id"]: r["answered_6000"] for r in scored["configs"]["index/nearest"]["rows"] if r["has_parts"]}
    mine = {c["id"]: info[c["id"]]["held"] for c in with_parts}
    results["4 same complete cases as the scorer"] = sorted(i for i in set(mine) | set(theirs)
                                                            if mine.get(i) != theirs.get(i))
    print("complete at 6,000 bytes: harness %d of %d, scorer %d of %d" % (
        sum(mine.values()), len(mine), sum(theirs.values()), len(theirs)))
    results["5 made replies correct and supported"] = checks.made_replies(
        with_parts, {i: t[0] for i, t in truth.items()}, {i: t[1] for i, t in truth.items()},
        {i: t[2] for i, t in truth.items()}, right_of)
    results["7 citations true and visible"] = checks.citations(
        cases, passages_of, scorer.FolderReader(folder, plan.mtimes), plan, scorer)

    ledger = None
    try:
        prompts = run.prepare(cases, passages_of)
        results["6 no forbidden mark"] = []
        if any(results.values()):
            return finish(work, results, None, notes)
        with open(work / "ledger.jsonl", "x", encoding="utf-8") as stream:
            ledger = run.Ledger(stream)
            ledger.write({"record": "try", "searchd_sha256": scorer.sha256_file(searchd),
                          "engine_commit": args.engine_commit, "page_commit": page_commit(),
                          "model_sha256": page_mod.MODEL_SHA256,
                          "archive_sha256_checked": bool(archive), "start_line": runtime.server_argv(
                              "llama-server", "FILE", args.port)[1:]})
            env = runtime.server_env(str(work / "llama-cache"))
            argv_server = runtime.server_argv(server, model, args.port)
            for number in (1, 2):
                server_process = runtime.Runtime(argv_server, args.port, str(work / ("server-pass%d.log" % number)),
                                                 env)
                with server_process as client:
                    print("pass %d: ready after %.1f s" % (number, server_process.ready_seconds), flush=True)
                    run.run_pass(client, number, cases, prompts, passages_of, truth, ledger, results,
                                 alive=server_process.alive)
    except run.Stop as stop:
        results.setdefault(stop.check, stop.failures)
        return finish(work, results, None, notes)

    text = report.summary(ledger.records, info)
    with open(work / "summary.md", "x", encoding="utf-8") as out:
        out.write(text + "\n")
    print(text)
    print("searchd sha256 %s" % scorer.sha256_file(searchd))
    print("ledger sha256 %s" % scorer.sha256_file(work / "ledger.jsonl"))
    print("page commit %s; whole try %.0f s; run folder %s" % (page_commit(), time.monotonic() - started, work.name))
    return finish(work, results, text, notes)


def write_checks(work: Path, results: dict) -> None:
    with open(work / "checks.json", "x", encoding="utf-8") as out:
        json.dump(results, out, ensure_ascii=False, indent=1)


def finish(work: Path, results: dict, text, notes: dict) -> int:
    """`notes`: check name -> what its line says in place of a bare "yes"."""
    print("\nchecks before anything counts:")
    for name in sorted(results):
        if results[name]:
            said = "; ".join(["no: " + "; ".join(map(str, results[name]))] + (["archive: not checked"]
                                                                          if name in notes else []))
        else:
            said = notes.get(name, "yes")
        print("  %s: %s" % (name, said))
    write_checks(work, results)
    return 0 if text is not None and not any(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
