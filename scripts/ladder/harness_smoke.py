#!/usr/bin/env python3
"""The smoke (S9-T27 ruling 11): small, one machine, marked *smoke, not a stage*.

    harness_smoke.py PHASE --root DIR --run NAME --searchd PATH --lib PATH [options]

PHASE, in this order: `build` (corpus, forecast, ways a, b, c), `check` (answers against the needles, the exact
plan, FTS5, the doors), `load` (the load at two rates, and the library from several threads), `report`.
Each phase writes new files under LADDER_ROOT/runs/NAME; nothing is removed or overwritten.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness_builds as hb  # noqa: E402
import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_doors as hd  # noqa: E402
import harness_fts5 as hf  # noqa: E402
import harness_load as hl  # noqa: E402
import harness_report as hrep  # noqa: E402
import harness_root as hr  # noqa: E402
import harness_sampler as hs  # noqa: E402
import harness_smokecorpus as hsc  # noqa: E402

STAGE = "smoke"
MARK = "smoke, not a stage"
TOP_K = 10
ORACLE_PER_KIND = 3  # questions of each kind put to the exact plan beside the index


def _save(run_dir: Path, name: str, value) -> None:
    with open(run_dir / (name + ".json"), "x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=1)


def _load(run_dir: Path, name: str):
    return json.loads((run_dir / (name + ".json")).read_text(encoding="utf-8"))


def _corpus(run_dir: Path) -> hc.Corpus:
    return hc.read(run_dir / "manifest.jsonl", run_dir / "needles.jsonl")


def params_of(needle, top_k: int = TOP_K) -> dict:
    params = {"query": needle.question, "top_k": top_k, "retrieval_mode": "lexical", "search_field": "both"}
    if needle.asker:
        params["principal_labels"] = list(needle.asker)
    return params


def phase_build(args, root: Path, run_dir: Path) -> None:
    loads = [list(os.getloadavg())]
    made = hsc.generate(run_dir, args.size, seed=args.seed, commit=hs.mb.git_head()["commit"] or "unknown")
    hr.record(root, args.run, "corpus", made["bytes"])
    corpus = _corpus(run_dir)
    wrong = hc.verify_files(corpus, made["corpus"], STAGE)
    if wrong:
        raise SystemExit("the corpus is not what the manifest says: %s" % wrong[:3])
    offered = corpus.offered_files(STAGE)
    eligible = {f.path: f.bytes for f in corpus.eligible_files(STAGE)}
    sizes = {f.path: f.bytes for f in offered}
    text = sum(eligible.values())
    labels = corpus.labels_by_path()
    out = {"loads": loads, "eligible_bytes": text, "offered_bytes": sum(sizes.values())}
    builds = {}
    for way in ("a", "b", "c"):
        figures = hr.forecast(text, way, args.batch_bytes)
        hr.check_start(root, figures["peak_disk_bytes"], figures["written_bytes"])
        index = run_dir / ("index-" + way)
        if way == "a":
            build = hb.run_way_a(args.lib, args.searchd, index, made["corpus"], offered, eligible, labels, run_dir,
                                 batch_bytes=args.batch_bytes, forecast=figures, root=root)
        elif way == "b":
            build = hb.run_way_b(args.searchd, index, made["corpus"], eligible, sizes, run_dir,
                                 max_total_bytes=int(sum(sizes.values()) * 1.05) + 2 ** 20, forecast=figures)
        else:
            build = hb.run_way_c(args.searchd, index, made["corpus"], eligible, sizes, run_dir,
                                 limit_bytes=args.control_limit, forecast=figures)
        hr.record(root, args.run, "way " + way, build["written_total_bytes"])
        builds[way] = build
        print("way %s: %s %s; written %d" % (way, build["status"], build["reason"], build["written_total_bytes"]),
              flush=True)
    loads.append(list(os.getloadavg()))
    out["builds"] = builds
    _save(run_dir, "build", out)


def _ask_all(corpus, folder, labels, ask) -> tuple:
    """Every needle asked by its own asker, and every labelled needle also by a caller with no label."""
    checks, answers = [], {}
    for needle in corpus.stage_needles(STAGE):
        results = ask(needle, needle.asker)
        answers[needle.id] = results
        checks.append(hk.check_answer(folder, needle, results, labels, needle.asker, TOP_K))
        if needle.asker:
            checks.append(hk.check_answer(folder, needle, ask(needle, ()), labels, (), TOP_K))
    return checks, answers


def phase_check(args, root: Path, run_dir: Path) -> None:
    corpus, folder = _corpus(run_dir), run_dir / "corpus"
    labels = corpus.labels_by_path()
    out = {"loads": [list(os.getloadavg())]}
    with hd.Serve(args.searchd, run_dir / "index-a") as server:
        import http.client

        def ask(needle, held):
            params = params_of(needle)
            params.pop("principal_labels", None)
            if held:
                params["principal_labels"] = list(held)
            connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=60)
            connection.request("POST", "/", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "search_knowledge",
                                                        "params": params}).encode("utf-8"))
            body = json.loads(connection.getresponse().read())
            connection.close()
            if "error" in body:
                raise RuntimeError("serve refused: %s" % body["error"])
            return hk.results_of(body["result"], "ladder")

        out["serve_checks"], _ = _ask_all(corpus, folder, labels, ask)
    print("serve answers checked: %d" % len(out["serve_checks"]), flush=True)

    # The command line on the bulk index, and the exact plan beside it: the engine's own search without an index.
    needles = [n for n in corpus.stage_needles(STAGE) if not n.asker]
    chosen = [n for kind in hk.KIND_ORDER for n in [m for m in needles if m.kind == kind][:ORACLE_PER_KIND]]
    cli_checks, differs, direct_seconds = [], [], []
    for needle in chosen:
        indexed = hk.results_of(hd.cli_query(args.searchd, run_dir / "index-b", needle.question, TOP_K))
        started = time.monotonic()
        direct = hk.results_of(hd.direct_search(args.searchd, folder, needle.question, TOP_K))
        direct_seconds.append(time.monotonic() - started)
        # The bulk index knows no labels, so the labelled files are held against no one here.
        cli_checks.append(hk.check_answer(folder, needle, indexed, {}, (), TOP_K))
        if not hk.same_plan(indexed, direct):
            differs.append(needle.id)
    out["cli_checks"], out["oracle"] = cli_checks, {"compared": len(chosen), "differs": differs,
                                                    "direct_seconds": direct_seconds}
    print("exact plan: %d compared, %d differ" % (len(chosen), len(differs)), flush=True)

    connection, built = hf.build(folder, run_dir / "index-fts5")
    hr.record(root, args.run, "fts5", built["index_bytes"])
    fts_checks, times = [], []
    for needle in corpus.stage_needles(STAGE):
        started = time.monotonic()
        results = hf.search(connection, needle.question, TOP_K)
        times.append(time.monotonic() - started)
        fts_checks.append(hk.check_answer(folder, needle, results, {}, needle.asker, TOP_K))
    connection.close()
    out["fts5"] = {"settings": hf.SETTINGS, "build": built, "checks": fts_checks,
                   "query_seconds_p50": hl.percentile(times, 0.5), "query_seconds_p95": hl.percentile(times, 0.95)}
    print("fts5 built in %.1f s" % built["seconds"], flush=True)

    out["mcp"] = hd.mcp_one_call(args.searchd, run_dir / "index-b", chosen[0].question)
    out["rg"] = ("installed; the harness does not run it yet" if shutil.which("rg")
                 else "not run: not installed")
    out["loads"].append(list(os.getloadavg()))
    _save(run_dir, "check", out)


def _classifier(corpus, folder, labels, seen: list):
    by_id = {n.id: n for n in corpus.needles}

    def classify(record, result):
        needle = by_id[record["needle"]]
        check = hk.check_answer(folder, needle, hk.results_of(result, "ladder"), labels, needle.asker, TOP_K)
        seen.append(check)
        if check["citation_unreadable"] or check["label_leak"]:
            return "wrong", "a citation does not read back or a passage is not the caller's to see"
        return check["verdict"], ""
    return classify


def _one_load(arm, transport, clock, corpus, folder, labels, rate, seconds, seed, seen) -> dict:
    needles = corpus.stage_needles(STAGE)
    questions = {n.id: {"params": params_of(n)} for n in needles}
    items = hl.schedule([n.id for n in needles], rate, seconds, seed)
    records = hl.drive(items, transport, questions, clock, classify=_classifier(corpus, folder, labels, seen))
    row = hl.account(records)
    if row["problems"]:
        raise RuntimeError("the ledger of offered questions is wrong: %s" % row["problems"][:3])
    row.update({"arm": arm, "rate_per_second": rate, "seconds": seconds, "clients": hl.CLIENTS})
    return row


def phase_load(args, root: Path, run_dir: Path) -> None:
    corpus, folder = _corpus(run_dir), run_dir / "corpus"
    labels = corpus.labels_by_path()
    index = run_dir / "index-a"
    rows, seen, extra = [], [], {}
    loads = [list(os.getloadavg())]
    needle = corpus.stage_needles(STAGE)[0]
    with hd.Serve(args.searchd, index) as server:
        sampler = hs.Sampler(server.process.pid, [index], interval=0.1).start()
        clock = hl.RealClock()
        transport = hl.HttpTransport(clock, server.port)
        started = time.monotonic()
        first = transport.call({"id": 0}, {"params": params_of(needle)})
        extra["open_seconds"] = server.open_seconds
        extra["first_query_seconds"] = time.monotonic() - started
        if first[0] != "answer":
            raise RuntimeError("the first question failed: %s" % first[1])
        for number, rate in enumerate(args.rates):
            clock = hl.RealClock()
            rows.append(_one_load("searchd serve over loopback HTTP (one connection at a time)",
                                  hl.HttpTransport(clock, server.port), clock, corpus, folder, labels, rate,
                                  args.seconds, args.seed + number, seen))
            print("load %s/s: %s" % (rate, rows[-1]["outcomes"]), flush=True)
        costs = sampler.stop()
        extra["serve_costs"] = {k: costs[k] for k in ("peak_footprint_bytes", "peak_resident_bytes", "cpu_seconds",
                                                      "read_bytes", "written_bytes_logical")}
    library_rate = args.rates[-1]
    clock = hl.RealClock()
    library = hl.LibraryTransport(clock, str(args.lib), str(index))
    rows.append(_one_load("library ss_query on one handle from %d threads" % hl.CLIENTS, library, clock, corpus,
                          folder, labels, library_rate, args.library_seconds, args.seed + 9, seen))
    print("library load: %s" % rows[-1]["outcomes"], flush=True)
    loads.append(list(os.getloadavg()))
    _save(run_dir, "load", {"loads": loads, "rows": rows, "checks": seen, "extra": extra})


def _machine(loads: list) -> dict:
    def run(argv):
        return subprocess.run(argv, capture_output=True, text=True, timeout=30).stdout.strip()

    zig = shutil.which("zig")
    return {"chip_class": run(["sysctl", "-n", "machdep.cpu.brand_string"]) or "unknown",
            "memory_bytes": int(run(["sysctl", "-n", "hw.memsize"]) or 0),
            "os_version": "macOS " + run(["sw_vers", "-productVersion"]),
            "compiler": "zig " + (run([zig, "version"]) if zig else "unknown"),
            "load_average_start": [round(x, 2) for x in loads[0]],
            "load_average_end": [round(x, 2) for x in loads[-1]]}


def assemble(args, run_dir: Path) -> dict:
    corpus = _corpus(run_dir)
    build, check, load = _load(run_dir, "build"), _load(run_dir, "check"), _load(run_dir, "load")
    a = build["builds"]["a"]
    offered = corpus.offered_files(STAGE)
    eligible = {f.path: f.bytes for f in corpus.eligible_files(STAGE)}
    indexed = set(a["indexed_paths"])
    reasons = {f.path: f.status for f in offered if not f.eligible}
    reasons.update({p: why for p, why in a["left_out"].items() if p not in reasons})
    missing = hk.silently_missing(eligible, indexed, a["left_out"])
    waiting = [p for p in eligible if p not in indexed]
    checks = check["serve_checks"] + load["checks"]
    gates = hk.gates_at_zero(checks, check["oracle"]["compared"], check["oracle"]["differs"], missing, len(eligible))
    correct = all(g["verdict"] == "pass" for g in gates.values())
    failed = [k for k, v in gates.items() if v["verdict"] != "pass"]
    head = hs.mb.git_head()
    complete = a["status"] == "done" and not missing

    def gate(name, verdict, why):
        return {"gate": name, "verdict": verdict, "why": why}

    by_reason = {}
    for why in reasons.values():
        by_reason[why] = by_reason.get(why, 0) + 1
    loads = build["loads"] + check["loads"] + load["loads"]
    unmeasured = list(hs.ALWAYS_UNMEASURED) + [
        "swap growth", "power mode", "energy",
        "the free space before and after readers close (no reader was held open across a batch)",
        "the bytes of one request the host holds in memory, apart from the driver process's own footprint"]
    return {
        "form": "ladder-report-v1", "stage": "smoke, %d MB" % (args.size // 10 ** 6), "mark": MARK,
        "commands": ["python3 scripts/ladder/harness_smoke.py %s --root LADDER_ROOT --run %s --searchd SEARCHD "
                     "--lib LIBRARY" % (p, args.run) for p in ("build", "check", "load", "report")] +
                    ["way b: searchd index CORPUS --out INDEX " + " ".join(build["builds"]["b"]["arguments"]),
                     "way c: searchd index CORPUS --out INDEX " + " ".join(build["builds"]["c"]["arguments"])
                     + " (then the same with --update)",
                     "load: searchd serve INDEX --http 127.0.0.1:PORT"],
        "commit": head["commit"] + (" (tree changed)" if head.get("tracked_tree_changed") else ""),
        "binaries": {"searchd_sha256": hs.mb.sha256_file(args.searchd),
                     "library_sha256": hs.mb.sha256_file(args.lib)},
        "machine": _machine(loads),
        "corpus": {"seed": corpus.header["seed"], "generator_version": corpus.header["generator_version"],
                   "manifest_sha256": corpus.manifest_sha256, "needles_sha256": corpus.needles_sha256},
        "counts": {"files_offered": len(offered), "bytes_offered": sum(f.bytes for f in offered),
                   "files_indexed": len(indexed), "bytes_indexed": sum(eligible.get(p, 0) for p in indexed),
                   "files_waiting": len(waiting), "bytes_waiting": sum(eligible[p] for p in waiting),
                   "files_left_out": len(reasons), "left_out_by_reason": by_reason},
        "builds": [{k: v for k, v in build["builds"][w].items() if k != "indexed_paths"} for w in "abc"],
        "load": load["rows"],
        "gates_at_zero": gates,
        "figures": {"found_by_kind_serve_way_a": hk.figures(check["serve_checks"]),
                    "found_by_kind_cli_way_b_%d_questions" % check["oracle"]["compared"]: hk.figures(check["cli_checks"]),
                    "serve": load["extra"],
                    "no_answer_questions_that_got_results": sum(1 for c in check["serve_checks"]
                                                               if c["kind"] == "no_answer" and c["results"])},
        "controls": {
            "fts5": {"settings": check["fts5"]["settings"], "build": check["fts5"]["build"],
                     "found_by_kind": hk.figures(check["fts5"]["checks"]),
                     "citations_unreadable": sum(len(c["citation_unreadable"]) for c in check["fts5"]["checks"]),
                     "query_seconds_p50": check["fts5"]["query_seconds_p50"],
                     "query_seconds_p95": check["fts5"]["query_seconds_p95"]},
            "direct_search_no_index": {"questions": check["oracle"]["compared"],
                                       "differ": check["oracle"]["differs"],
                                       "seconds_p50": hl.percentile(check["oracle"]["direct_seconds"], 0.5)},
            "cli_door_way_b": {"questions": len(check["cli_checks"]),
                               "citations_unreadable": sum(len(c["citation_unreadable"]) for c in check["cli_checks"])},
            "mcp_one_call": check["mcp"], "rg": check["rg"]},
        "unmeasured": unmeasured,
        "plan_gates": [
            gate("complete ingest", "pass" if complete else "fail",
                 "every eligible file of this small corpus indexed or named (way a)" if complete
                 else "way a: %s; %d silently missing" % (a["reason"], len(missing))),
            gate("correctness", "pass" if correct else "fail",
                 "all five counts are zero" if correct else "not zero or not run: %s" % ", ".join(failed)),
            gate("stable updates", "not run", "no update arm in this task"),
            gate("resource safety", "reported (no gate yet)", "peaks and forecasts are in the builds"),
            gate("build", "reported (no gate yet)", "seconds per batch are in the builds"),
            gate("search", "reported (no gate yet)", "the load table"),
            gate("relevance", "reported (no gate yet)", "FTS5 beside it; no margin is fixed"),
            gate("llm utility", "not run", "no model before the report on 1 GB"),
            gate("efficiency", "not run", "no cost per grounded answer without a model"),
            gate("durability", "not run", "the engine's conformance suites are not run by the harness")]}


def phase_report(args, root: Path, run_dir: Path) -> None:
    data, page = hrep.write(assemble(args, run_dir), run_dir / "report", root)
    print("written: %s and %s under LADDER_ROOT" % (data.name, page.name))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("phase", choices=("build", "check", "load", "report"))
    parser.add_argument("--root")
    parser.add_argument("--run", required=True)
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--lib", type=Path, required=True)
    parser.add_argument("--size", type=int, default=90_000_000)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--batch-bytes", type=int, default=32 * 1024 * 1024)
    parser.add_argument("--control-limit", type=int, default=32 * 1024 * 1024,
                        help="way c's --max-total-bytes (the smoke's lowered limit; the default is 512 MiB)")
    parser.add_argument("--rates", type=float, nargs="+", default=[10.0, 100.0])
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--library-seconds", type=float, default=20.0)
    args = parser.parse_args(argv)
    args.searchd, args.lib = args.searchd.resolve(), args.lib.resolve()
    try:
        root = hr.init(hr.resolve(args.root))
        run_dir = root / "runs" / args.run
        if args.phase == "build":
            run_dir.mkdir(parents=True)
        {"build": phase_build, "check": phase_check, "load": phase_load, "report": phase_report}[args.phase](
            args, root, run_dir)
    except hr.Refused as exc:
        print("refused: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
