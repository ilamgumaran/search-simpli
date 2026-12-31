#!/usr/bin/env python3
"""Run one stage of the ladder, one command for each step (S9-T28).

    harness_stage.py corpus   --root DIR --run NAME --stage 100MB --way a --searchd PATH --lib PATH [options]
    harness_stage.py validate --root DIR --run NAME
    harness_stage.py build    --root DIR --run NAME
    harness_stage.py check    --root DIR --run NAME
    harness_stage.py load     --root DIR --run NAME
    harness_stage.py control  --root DIR --run NAME
    harness_stage.py report   --root DIR --run NAME [--with OTHER_RUN ...]

`corpus` writes the run's settings (stage, way, seed, rare share, limits, the memory line) into the run's folder,
then makes the stage's corpus or finds it. Every later step reads the settings from there and takes no setting of
its own. A run builds by one way. Each step writes new files under LADDER_ROOT/runs/NAME, refuses when its output
is already there, and removes nothing. The report of a stage is assembled from the runs named to it.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import http.client
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_manifest  # noqa: E402
import common  # noqa: E402
import gen_corpus  # noqa: E402
import harness_builds as hb  # noqa: E402
import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_doors as hd  # noqa: E402
import harness_forecast as hfc  # noqa: E402
import harness_fts5 as hf  # noqa: E402
import harness_load as hl  # noqa: E402
import harness_report as hrep  # noqa: E402
import harness_sampler as hs  # noqa: E402

TOP_K = 10
PLAN_DEPTH = 50  # answers are kept this deep, so that equal scores at the tenth place can be told apart
ORACLE_PER_KIND = {"100MB": 3, "1GB": 3, "10GB": 1}  # one search without an index takes minutes at 10 GB
STEPS = ("corpus", "validate", "build", "check", "load", "control", "report")


# run folder -> digest of the settings this step read; every step's output carries it
_read_settings: dict = {}


def _digest(run_dir: Path) -> str:
    return hashlib.sha256((run_dir / "settings.json").read_bytes()).hexdigest()


def _save(run_dir: Path, name: str, value) -> None:
    if name != "settings":
        value = dict(value, settings_sha256=_read_settings[str(run_dir)])
    with open(run_dir / (name + ".json"), "x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=1)


def _load(run_dir: Path, name: str):
    return json.loads((run_dir / (name + ".json")).read_text(encoding="utf-8"))


def _refuse_output(run_dir: Path, *names: str) -> None:
    for name in names:
        if (run_dir / name).exists():
            raise common.Refused("this run holds %s already; a step is not run twice and nothing is written over" % name)


def _need(run_dir: Path, name: str, step: str) -> dict:
    if not (run_dir / (name + ".json")).is_file():
        raise common.Refused("run `%s` first" % step)
    return _load(run_dir, name)


def run_dir_of(root: Path, name: str) -> Path:
    if Path(name).name != name:
        raise common.Refused("--run is one folder name")
    return root / "runs" / name


def settings_of(run_dir: Path) -> dict:
    """The run's settings, with the binaries held to what they were."""
    _need(run_dir, "settings", "corpus")
    text = (run_dir / "settings.json").read_bytes()
    _read_settings[str(run_dir)] = hashlib.sha256(text).hexdigest()
    settings = json.loads(text)
    for key in ("searchd", "lib"):
        if hs.mb.sha256_file(Path(settings[key])) != settings[key + "_sha256"]:
            raise common.Refused("the %s is not the one the run was set up with" % key)
    return settings


def corpus_of(root: Path, run_dir: Path) -> tuple:
    """(corpus, its indexed folder), held to the manifest the run was set up with."""
    record = _need(run_dir, "corpus", "corpus")
    top = root / record["name"]
    corpus = hc.read(top / "manifest.jsonl", top / "needles.jsonl")
    if (corpus.manifest_sha256, corpus.needles_sha256) != (record["manifest_sha256"], record["needles_sha256"]):
        raise common.Refused("the corpus's manifest or needles changed since the run was set up")
    return corpus, top / "corpus"


def all_listed(corpus, folder) -> None:
    unlisted = hc.unlisted_files(corpus, folder)
    if unlisted:
        raise common.Refused("the corpus holds %d file(s) that the manifest does not name, the first %s"
                             % (len(unlisted), unlisted[0]))


def verified(corpus, folder, stage: str) -> set:
    """The eligible paths, after the folder has been held against the manifest byte for byte."""
    all_listed(corpus, folder)
    wrong = hc.verify_files(corpus, folder, stage)
    if wrong:
        raise common.Refused("the corpus is not the manifest's: %d file(s), the first %s (%s)"
                             % (len(wrong), wrong[0][0], wrong[0][1]))
    return {f.path for f in corpus.eligible_files(stage)}


def params_of(needle, held=None, top_k: int = TOP_K) -> dict:
    params = {"query": needle.question, "top_k": top_k, "retrieval_mode": "lexical", "search_field": "both"}
    held = needle.asker if held is None else held
    if held:
        params["principal_labels"] = list(held)
    return params


# -- corpus -------------------------------------------------------------------

def settings_from(args) -> dict:
    searchd, lib = args.searchd.resolve(), args.lib.resolve()
    gen_corpus.check_rare_share(args.rare_share)
    if args.batch_bytes > hb.BATCH_CAP:
        raise common.Refused("a batch of way a is never larger than %d bytes" % hb.BATCH_CAP)
    if bool(args.index_ratio) != bool(args.ratio_measured_at):
        raise common.Refused("--index-ratio and --ratio-measured-at go together: a ratio is a measured one")
    return {"stage": args.stage, "way": args.way, "seed": args.seed, "rare_share": args.rare_share,
            "scale": args.scale, "vocabulary": args.vocabulary, "two_facts": args.two_facts,
            "target_bytes": common.stage_bytes(args.stage, args.scale),
            "searchd": str(searchd), "lib": str(lib), "searchd_sha256": hs.mb.sha256_file(searchd),
            "lib_sha256": hs.mb.sha256_file(lib), "batch_bytes": args.batch_bytes,
            "control_limit_bytes": args.control_limit, "max_total_bytes": args.max_total_bytes,
            "memory_line_bytes": args.memory_line, "process_timeout_s": args.process_timeout,
            "index_ratio": args.index_ratio, "ratio_measured_at": args.ratio_measured_at,
            "rates": args.rates, "seconds": args.seconds, "library_seconds": args.library_seconds,
            "oracle_per_kind": args.oracle_per_kind if args.oracle_per_kind is not None
            else ORACLE_PER_KIND[args.stage], "top_k": TOP_K, "plan_depth": PLAN_DEPTH}


def step_corpus(args, root: Path, run_dir: Path) -> None:
    missing = [n for n in ("stage", "way", "searchd", "lib") if getattr(args, n) is None]
    if missing:
        raise common.Refused("`corpus` needs --%s" % ", --".join(missing))
    settings = settings_from(args)
    run_dir.mkdir(parents=True, exist_ok=True)
    _refuse_output(run_dir, "settings.json", "corpus.json")
    _save(run_dir, "settings", settings)
    _read_settings[str(run_dir)] = _digest(run_dir)
    name = gen_corpus.default_name(args.stage, args.seed, args.rare_share, args.two_facts)
    top = root / name
    record = {"name": name, "made": False}
    if top.exists():
        with open(top / "manifest.jsonl", encoding="ascii") as handle:
            header = json.loads(handle.readline())
        wanted = {"seed": args.seed, "scale": args.scale, "target_bytes": settings["target_bytes"],
                  "track_shares": gen_corpus.track_shares(args.rare_share),
                  "generator_version": gen_corpus.generator_version(args.two_facts)}
        other = [k for k, v in wanted.items() if header.get(k) != v]
        if other:
            raise common.Refused("the corpus found at %s differs in %s" % (name, ", ".join(other)))
    else:
        made = gen_corpus.make_stage(root, settings["target_bytes"], name, args.seed, args.scale, args.rare_share,
                                     vocabulary=args.vocabulary, two_facts=args.two_facts)
        record.update({"made": True, "report": made})
    corpus = hc.read(top / "manifest.jsonl", top / "needles.jsonl")
    record.update({"manifest_sha256": corpus.manifest_sha256, "needles_sha256": corpus.needles_sha256})
    _save(run_dir, "corpus", record)
    print("corpus %s %s: %d files, %d needles" % (name, "made" if record["made"] else "found", len(corpus.files),
                                                   len(corpus.needles)))


# -- validate -----------------------------------------------------------------

def step_validate(args, root: Path, run_dir: Path) -> None:
    settings = settings_of(run_dir)
    _refuse_output(run_dir, "validate.json")
    corpus_of(root, run_dir)
    top = root / _load(run_dir, "corpus")["name"]
    costs = hs.run_sampled([sys.executable, check_manifest.__file__, top], run_dir,
                           timeout_s=settings["process_timeout_s"])
    _save(run_dir, "validate", {"returncode": costs["returncode"], "output": costs["stdout"] + costs["stderr"],
                                "seconds": costs["seconds"], "peak_footprint_bytes": costs["peak_footprint_bytes"]})
    print(costs["stdout"], end="")
    if costs["returncode"] != 0:
        raise common.Refused("the corpus does not pass its validator")
    print("validator: %.1f s, peak footprint %s bytes" % (costs["seconds"], costs["peak_footprint_bytes"]))


# -- build --------------------------------------------------------------------

def forecast_of(settings: dict, offered: list, eligible: dict) -> dict:
    text = sum(eligible.values())
    way, batch = settings["way"], settings["batch_bytes"]
    ends = None
    if way == "a":
        ends, done = [], 0
        for group in hb.batches(offered, batch):
            done += sum(f.bytes for f in group if f.path in eligible)
            ends.append(done)
    if way == "c":
        batch = settings["control_limit_bytes"] or hb.BATCH_CAP
    return hfc.forecast(text, way, batch, settings["index_ratio"] or hfc.INDEX_RATIO, batch_ends=ends,
                        measured_at=settings["ratio_measured_at"])


def step_build(args, root: Path, run_dir: Path) -> None:
    settings = settings_of(run_dir)
    if _need(run_dir, "validate", "validate")["returncode"] != 0:
        raise common.Refused("the corpus did not pass its validator")
    _refuse_output(run_dir, "build.json", "index")
    corpus, folder = corpus_of(root, run_dir)
    stage, way = settings["stage"], settings["way"]
    all_listed(corpus, folder)
    offered = corpus.offered_files(stage)
    eligible = {f.path: f.bytes for f in corpus.eligible_files(stage)}
    sizes = {f.path: f.bytes for f in offered}
    figures = forecast_of(settings, offered, eligible)
    common.check_start(root, figures["peak_disk_bytes"], figures["written_bytes"])
    loads = [list(os.getloadavg())]
    index = run_dir / "index"
    line, timeout = settings["memory_line_bytes"], settings["process_timeout_s"]
    searchd, lib = Path(settings["searchd"]), Path(settings["lib"])
    try:
        build = _build(settings, way, searchd, lib, index, folder, corpus, offered, eligible, sizes, figures, root,
                       run_dir, line, timeout)
    except common.Ended:  # the child has been ended; what is on the disk goes on the ledger
        common.ledger_add(root, "%s way %s, the driver ended by a signal" % (run_dir.name, way),
                          common.bytes_under(run_dir))
        raise
    common.ledger_add(root, "%s way %s" % (run_dir.name, way), build["written_total_bytes"])
    controls = hk.control_outcomes([f for f in offered if not f.eligible], set(build["indexed_paths"]),
                                   build["control_passages"], build["left_out"], build["not_read"])
    generation = build["rows"][-1]["generation_bytes"] if build["rows"] else None
    indexed_bytes = sum(eligible.get(p, 0) for p in build["indexed_paths"])
    loads.append(list(os.getloadavg()))
    _save(run_dir, "build", {
        "loads": loads, "commit": _commit(), "eligible_bytes": sum(eligible.values()),
        "offered_bytes": sum(sizes.values()), "build": build, "corpus_controls": controls,
        "index_bytes_per_text_byte": generation / indexed_bytes if generation and indexed_bytes else None})
    print("way %s: %s %s; batches %d; written %d; highest footprint %s bytes; controls counted %d" % (
        way, build["status"], build["reason"], len(build["rows"]), build["written_total_bytes"],
        build["highest_footprint_bytes"], controls["counted"]), flush=True)


def _build(settings, way, searchd, lib, index, folder, corpus, offered, eligible, sizes, figures, root, run_dir, line,
           timeout) -> dict:
    if way == "a":
        return hb.run_way_a(lib, searchd, index, folder, offered, eligible, corpus.labels_by_path(), run_dir,
                             batch_bytes=settings["batch_bytes"], forecast=figures, root=root, memory_line=line,
                             timeout_s=timeout)
    if way == "b":
        limit = settings["max_total_bytes"] or int(sum(sizes.values()) * 1.05) + 2 ** 20
        return hb.run_way_b(searchd, index, folder, eligible, sizes, run_dir, max_total_bytes=limit,
                            forecast=figures, memory_line=line, timeout_s=timeout)
    return hb.run_way_c(searchd, index, folder, eligible, sizes, run_dir, limit_bytes=settings["control_limit_bytes"],
                        forecast=figures, memory_line=line, timeout_s=timeout)


# -- check --------------------------------------------------------------------

def _built(run_dir: Path) -> dict:
    built = _need(run_dir, "build", "build")
    if built["build"]["status"] == hb.STOPPED:
        raise common.Refused("the build was stopped at the memory line: there is no index to ask")
    if built["build"].get("broken") and not built["build"]["indexed_files"]:
        raise common.Refused("the build did not end (%s): there is no index to ask" % built["build"]["reason"])
    return built


def _ask(port: int, params: dict, timeout: float) -> tuple:
    """(the results in the harness's form, the whole answer)."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    connection.request("POST", "/", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "search_knowledge",
                                                "params": params}).encode("utf-8"))
    body = json.loads(connection.getresponse().read())
    connection.close()
    if "error" in body:
        raise RuntimeError("serve refused: %s" % body["error"])
    return hk.results_of(body["result"], "ladder"), body["result"]


def step_check(args, root: Path, run_dir: Path) -> None:
    settings = settings_of(run_dir)
    _built(run_dir)
    _refuse_output(run_dir, "check.json")
    corpus, folder = corpus_of(root, run_dir)
    stage, way, timeout = settings["stage"], settings["way"], settings["process_timeout_s"]
    searchd, index = Path(settings["searchd"]), run_dir / "index"
    eligible = verified(corpus, folder, stage)
    needles = corpus.stage_needles(stage)
    # Only way a's host gives the engine labels: a folder walk knows none.
    labelled = way == "a"
    labels = corpus.labels_by_path()
    every = tuple(sorted({label for held in labels.values() for label in held})) if labelled else ()
    out = {"loads": [list(os.getloadavg())]}
    checks, plan, doors = [], {}, []
    with hd.Serve(searchd, index, limit_s=timeout) as server:
        for needle in needles:
            results, raw = _ask(server.port, params_of(needle), timeout)
            checks.append(hk.check_answer(folder, needle, results, labels, needle.asker, TOP_K, labelled,
                                          eligible=eligible, raw=raw))
            if needle.asker and labelled:
                other, raw = _ask(server.port, params_of(needle, ()), timeout)
                checks.append(hk.check_answer(folder, needle, other, labels, (), TOP_K, eligible=eligible, raw=raw))
            if not needle.asker:  # asked, on way a, by one who sees every file, as a folder index does
                deep, _raw = _ask(server.port, params_of(needle, every, PLAN_DEPTH), timeout)
                plan[needle.id] = {"kind": needle.kind, "results": hk.shape_of(deep),
                                   "marks": hk.marks_of(folder, deep, labels if labelled else {}, every, eligible)}
                # The serve door against the command line, both asked without labels, ten deep.
                line = hk.results_of(hd.cli_query(searchd, index, needle.question, TOP_K, timeout_s=timeout))
                doors.append((needle.id, needle.kind, hk.shape_of(results), hk.shape_of(line)))
    out["serve_checks"], out["plan_answers"] = checks, plan
    out["doors"] = hk.plan_summary(doors, TOP_K)
    print("serve against the command line: %d compared, %d the same"
          % (out["doors"]["compared"], out["doors"]["same"]), flush=True)
    print("answers checked: %d; kept for the exact plan: %d" % (len(checks), len(plan)), flush=True)

    if way == "b":  # beside the engine's own search without an index
        number = settings["oracle_per_kind"]
        chosen = [n for kind in hk.KIND_ORDER for n in [m for m in needles if m.kind == kind][:number]]
        limit = settings["max_total_bytes"] or int(sum(f.bytes for f in corpus.offered_files(stage)) * 1.05) + 2 ** 20
        pairs, seconds = [], []
        for needle in chosen:
            indexed = hk.results_of(hd.cli_query(searchd, index, needle.question, PLAN_DEPTH, timeout_s=timeout))
            started = time.monotonic()
            try:  # it holds as much memory as the build, so it runs under the same line
                direct = hk.results_of(hd.direct_search(searchd, folder, needle.question, PLAN_DEPTH,
                                                        max_total_bytes=limit, timeout_s=timeout,
                                                        memory_line=settings["memory_line_bytes"], run_dir=run_dir))
            except (hd.Stopped, RuntimeError) as exc:
                out["oracle_stopped"] = str(exc)
                print("the search without an index was not finished: %s" % exc, flush=True)
                break
            seconds.append(time.monotonic() - started)
            pairs.append((needle.id, needle.kind, hk.shape_of(indexed), hk.shape_of(direct)))
        if "oracle_stopped" not in out:
            out["oracle"] = dict(hk.plan_summary(pairs, TOP_K), seconds=seconds, per_kind=number)
            print("against the search without an index: %d compared, %d the same, %d differ, %d in order of equal "
                  "scores" % tuple(out["oracle"][k] for k in ("compared", "same", "differ", "order_of_equal_scores")),
                  flush=True)

    out["mcp"] = hd.mcp_one_call(searchd, index, needles[0].question)
    out["rg"] = "installed; the harness does not run it" if shutil.which("rg") else "not run: not installed"
    out["loads"].append(list(os.getloadavg()))
    _save(run_dir, "check", out)


# -- load ---------------------------------------------------------------------

def _classifier(corpus, folder, labels, labelled: bool, seen: list, eligible: set):
    by_id = {n.id: n for n in corpus.needles}

    def classify(record, result):
        needle = by_id[record["needle"]]
        check = hk.check_answer(folder, needle, hk.results_of(result, "ladder"), labels, needle.asker, TOP_K,
                                labelled, eligible=eligible, raw=result)
        seen.append(check)
        if check["citation_unreadable"] or check["label_leak"]:
            return "wrong", "a citation does not read back or a passage is not the caller's to see"
        return check["verdict"], ""
    return classify


def step_load(args, root: Path, run_dir: Path) -> None:
    settings = settings_of(run_dir)
    _built(run_dir)
    _refuse_output(run_dir, "load.json")
    corpus, folder = corpus_of(root, run_dir)
    labelled, labels = settings["way"] == "a", corpus.labels_by_path()
    eligible = verified(corpus, folder, settings["stage"])
    needles = corpus.stage_needles(settings["stage"])
    answerable = {n.id for n in needles if n.places}
    questions = {n.id: {"params": params_of(n)} for n in needles}
    index = run_dir / "index"
    rows, seen, extra = [], [], {}
    loads = [list(os.getloadavg())]

    def one(arm, transport, clock, rate, seconds, seed):
        items = hl.schedule([n.id for n in needles], rate, seconds, seed)
        records = hl.drive(items, transport, questions, clock,
                           classify=_classifier(corpus, folder, labels, labelled, seen, eligible))
        row = hl.account(records, answerable=answerable)
        if row["problems"]:
            raise RuntimeError("the ledger of offered questions is wrong: %s" % row["problems"][:3])
        row.update({"arm": arm, "rate_per_second": rate, "seconds": seconds, "clients": hl.CLIENTS})
        rows.append(row)
        print("load %s/s: %s" % (rate, row["outcomes"]), flush=True)

    with hd.Serve(Path(settings["searchd"]), index, limit_s=settings["process_timeout_s"]) as server:
        sampler = hs.Sampler(server.process.pid, [index], interval=0.1).start()
        clock = hl.RealClock()
        started = time.monotonic()
        first = hl.HttpTransport(clock, server.port).call({"id": 0}, {"params": params_of(needles[0])})
        extra["open_seconds"] = server.open_seconds
        extra["first_query_seconds"] = time.monotonic() - started
        if first[0] != "answer":
            raise RuntimeError("the first question failed: %s" % first[1])
        for number, rate in enumerate(settings["rates"]):
            clock = hl.RealClock()
            one("searchd serve over loopback HTTP (one connection at a time)", hl.HttpTransport(clock, server.port),
                clock, rate, settings["seconds"], settings["seed"] + number)
        costs = sampler.stop()
        extra["serve_costs"] = {k: costs[k] for k in ("peak_footprint_bytes", "peak_resident_bytes", "cpu_seconds",
                                                      "read_bytes", "written_bytes_logical")}
    if settings["library_seconds"]:
        clock = hl.RealClock()
        library = hl.LibraryTransport(clock, settings["lib"], str(index))
        one("library ss_query on one handle from %d threads" % hl.CLIENTS, library, clock, settings["rates"][-1],
            settings["library_seconds"], settings["seed"] + 9)
    loads.append(list(os.getloadavg()))
    _save(run_dir, "load", {"loads": loads, "rows": rows, "checks": seen, "extra": extra})


# -- control ------------------------------------------------------------------

def step_control(args, root: Path, run_dir: Path) -> None:
    settings = settings_of(run_dir)
    _refuse_output(run_dir, "control.json", "fts5")
    corpus, folder = corpus_of(root, run_dir)
    stage = settings["stage"]
    need = 3 * sum(f.bytes for f in corpus.eligible_files(stage))  # a rough forecast: an index with its own copy
    common.check_start(root, need, need)
    loads = [list(os.getloadavg())]
    started = time.monotonic()
    before = hs.usage_of(os.getpid())
    connection, built = hf.build(folder, run_dir / "fts5")
    after = hs.usage_of(os.getpid())
    built["seconds_in_all"] = time.monotonic() - started
    # What it wrote, by the engine's builds' measure: the larger of what is on the disk and the system's count.
    built["written_bytes"] = max(built["index_bytes"], after["logical_written_bytes"] - before["logical_written_bytes"]
                                 if before and after else 0)
    common.ledger_add(root, "%s fts5" % run_dir.name, built["written_bytes"])
    checks, times = [], []
    eligible = {f.path for f in corpus.eligible_files(stage)}
    for needle in corpus.stage_needles(stage):
        started = time.monotonic()
        results = hf.search(connection, needle.question, TOP_K)
        times.append(time.monotonic() - started)
        checks.append(hk.check_answer(folder, needle, results, {}, needle.asker, TOP_K, False, eligible=eligible))
    connection.close()
    loads.append(list(os.getloadavg()))
    _save(run_dir, "control", {"loads": loads, "settings": hf.SETTINGS, "build": built, "checks": checks,
                               "query_seconds_p50": hl.percentile(times, 0.5),
                               "query_seconds_p95": hl.percentile(times, 0.95)})
    print("fts5 built in %.1f s, %d bytes" % (built["seconds"], built["index_bytes"]), flush=True)


# -- report -------------------------------------------------------------------

def _commit() -> str:
    head = hs.mb.git_head()
    return (head["commit"] or "unknown") + (" (tree changed)" if head.get("tracked_tree_changed") else "")


def _machine(loads: list) -> dict:
    def run(argv):
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    zig = shutil.which("zig")
    return {"chip_class": run(["sysctl", "-n", "machdep.cpu.brand_string"]) or "unknown",
            "memory_bytes": int(run(["sysctl", "-n", "hw.memsize"]) or 0),
            "os_version": "macOS " + run(["sw_vers", "-productVersion"]),
            "compiler": "zig " + (run([zig, "version"]) if zig else "unknown"),
            "load_average_start": [round(x, 2) for x in loads[0]],
            "load_average_end": [round(x, 2) for x in loads[-1]]}


def gather(root: Path, names: list) -> list:
    """What each named run holds; refused when they are not runs of one stage."""
    runs = []
    for name in names:
        run_dir = run_dir_of(root, name)
        run = {"name": name, "settings": _need(run_dir, "settings", "corpus"),
               "corpus": _need(run_dir, "corpus", "corpus"), "validate": _need(run_dir, "validate", "validate"),
               "built": _need(run_dir, "build", "build")}
        for step in ("check", "load", "control"):
            run[step] = _load(run_dir, step) if (run_dir / (step + ".json")).is_file() else None
        current = _digest(run_dir)
        other = [step for step, key in (("corpus", "corpus"), ("validate", "validate"), ("build", "built"),
                                        ("check", "check"), ("load", "load"), ("control", "control"))
                 if run[key] is not None and run[key].get("settings_sha256") != current]
        if other:
            raise common.Refused("run %s: the step(s) %s did not read the settings the run holds now"
                                 % (name, ", ".join(other)))
        runs.append(run)
    first = runs[0]
    for run in runs[1:]:
        for where, key in (("settings", "stage"), ("settings", "seed"), ("settings", "rare_share"),
                           ("settings", "scale"), ("corpus", "manifest_sha256"), ("corpus", "needles_sha256"),
                           ("settings", "searchd_sha256"), ("settings", "lib_sha256")):
            if run[where][key] != first[where][key]:
                raise common.Refused("runs %s and %s differ in %s: they are not one stage"
                                     % (first["name"], run["name"], key))
    ways = [r["settings"]["way"] for r in runs]
    if len(set(ways)) != len(ways):
        raise common.Refused("two runs of one way: a report takes one run for each way")
    return sorted(runs, key=lambda r: r["settings"]["way"])


def _whole(run: dict) -> bool:
    """Does this run's index claim the whole stage? A control that stood still, a stopped build and a build that did
    not end do not."""
    build = run["built"]["build"]
    status = build["status"]
    return status != hb.STOPPED and not build.get("broken") and (run["settings"]["way"] != "c" or status == "done")


def _unjudged(runs: list) -> list:
    """Why a run that was named leaves the gates on answers without it. The control that stands still is expected."""
    why = []
    for run in runs:
        way, build = run["settings"]["way"], run["built"]["build"]
        if build.get("broken"):
            why.append("run %s (way %s): its build did not end" % (run["name"], way))
        elif not run["check"] and (way != "c" or build["status"] == "done"):
            why.append("run %s (way %s) has no check" % (run["name"], way))
    return why


def _load_row(row: dict) -> dict:
    """A load's row as a report names it: the outcomes speak of places, not of an answer being "part" or "whole"."""
    out = dict(row, outcomes={hk.LOAD_NAMES.get(k, k): v for k, v in row["outcomes"].items()})
    out["share_all_places_by_deadline"] = out.pop("share_whole_by_deadline")
    return out


def assemble(root: Path, runs: list, not_run: dict = None) -> dict:
    not_run = dict(not_run or {})
    by_way = {r["settings"]["way"]: r for r in runs}
    primary = runs[0]
    settings = primary["settings"]
    stage, scale = settings["stage"], settings["scale"]
    corpus, _folder = corpus_of(root, run_dir_of(root, primary["name"]))
    offered = corpus.offered_files(stage)
    eligible = {f.path: f.bytes for f in corpus.eligible_files(stage)}
    first_build = primary["built"]["build"]
    indexed = set(first_build["indexed_paths"])
    waiting = [p for p in eligible if p not in indexed and p not in first_build["left_out"]]
    reasons = {}
    for line in offered:
        if line.path in indexed or line.path in waiting:
            continue
        reasons[line.path] = first_build["left_out"].get(line.path) or "not read (%s by the manifest)" % line.status
    by_reason = {}
    for why in reasons.values():
        by_reason[why] = by_reason.get(why, 0) + 1

    checks, missing, covered = [], [], 0
    for run in runs:
        if not _whole(run):
            continue
        for step, key in (("check", "serve_checks"), ("load", "checks")):
            if run[step]:
                checks += [dict(c, way=run["settings"]["way"]) for c in run[step][key]]
        build = run["built"]["build"]
        missing += ["way %s: %s" % (build["way"], p) for p in
                    hk.silently_missing(eligible, set(build["indexed_paths"]), build["left_out"])]
        covered += len(eligible)

    exact, between, doors = {}, None, []
    checked_b = by_way["b"]["check"] if "b" in by_way else None
    oracle = checked_b.get("oracle") if checked_b else None
    if oracle:
        exact["way b against the search without an index"] = oracle
    a, b = by_way.get("a"), by_way.get("b")
    if a and b and a["check"] and b["check"]:
        one, other = a["check"]["plan_answers"], b["check"]["plan_answers"]
        pairs = [(key, one[key]["kind"], one[key]["results"], other[key]["results"])
                 for key in sorted(set(one) & set(other))]
        between = hk.plan_summary(pairs, TOP_K)
        between["not_in_both"] = len(set(one) ^ set(other))
        exact["way a against way b, every question no label guards"] = between
    for run in runs:
        if _whole(run) and run["check"]:
            door = run["check"]["doors"]
            doors.append(door)
            exact["way %s: serve against the command line" % run["settings"]["way"]] = door
    compared, differs = hk.exact_plan(oracle, between, doors)
    gates = hk.gates_at_zero(checks, compared, [None] * differs, missing, covered)

    def leave_out(names, why):
        for name in names:
            if why and gates[name]["verdict"] == "pass":
                gates[name].update({"verdict": "not run", "why": "; ".join(why)})

    unjudged = _unjudged(runs)
    leave_out(("expected_place_missing", "citation_unreadable", "label_leak", "difference_from_exact_plan"), unjudged)
    leave_out(("silently_missing_files",), [w for w in unjudged if w.endswith("did not end")])
    stopped_oracle = checked_b.get("oracle_stopped") if checked_b else None
    if stopped_oracle:
        leave_out(("difference_from_exact_plan",), ["the search without an index was not finished"])
    failed = [k for k, v in gates.items() if v["verdict"] == "fail"]
    left = [k for k, v in gates.items() if v["verdict"] == "not run"]
    if failed:
        verdict, why = "fail", "not zero: %s" % ", ".join(failed)
        why += "; not run: %s" % ", ".join(left) if left else ""
    elif left:
        verdict, why = "not judged", "not run: %s" % ", ".join(left)
        why += " (%s)" % "; ".join(unjudged) if unjudged else ""
    else:
        verdict, why = "pass", "all five counts are zero"

    def gate(name, verdict, why):
        return {"gate": name, "verdict": verdict, "why": why}

    builds, commands = [], []
    for step in STEPS[:-1]:
        commands.append("python3 scripts/ladder/harness_stage.py %s --root LADDER_ROOT --run RUN%s" % (
            step, " --stage %s --way WAY --searchd SEARCHD --lib LIBRARY%s"
            % (stage, " --two-facts" if settings.get("two_facts") else "") if step == "corpus" else ""))
    commands.append("python3 scripts/ladder/harness_stage.py report --root LADDER_ROOT --run %s%s" % (
        primary["name"], " --with " + " ".join(r["name"] for r in runs[1:]) if len(runs) > 1 else ""))
    loads, load_rows, found, controls_by_way, memory, ratios = [], [], {}, {}, {}, {}
    ranked, deep = {}, {}
    kinds = {n.kind for n in corpus.stage_needles(stage)}
    for run in runs:
        way = run["settings"]["way"]
        build = dict(run["built"]["build"])
        build.pop("indexed_paths")
        build.pop("control_passages")
        build["run"] = run["name"]
        builds.append(build)
        if way == "b":
            commands.append("way b: searchd index CORPUS --out INDEX " + " ".join(build["arguments"]))
        elif way == "c":
            commands.append("way c: searchd index CORPUS --out INDEX " + " ".join(build["arguments"])
                            + " (then the same with --update)")
        loads += run["built"]["loads"]
        for step in ("check", "load", "control"):
            if run[step]:
                loads += run[step]["loads"]
        if run["load"]:
            load_rows += [dict(_load_row(row), way=way) for row in run["load"]["rows"]]
        if run["check"]:
            found["way %s" % way] = hk.figures(run["check"]["serve_checks"])
            ranked["way %s" % way] = hk.two_places(corpus.stage_needles(stage), run["check"]["plan_answers"])
            deep["way %s" % way] = hk.deep_answers(run["check"]["plan_answers"])
        controls_by_way["way %s" % way] = run["built"]["corpus_controls"]
        memory["way %s" % way] = {"highest_footprint_bytes": build["highest_footprint_bytes"],
                                  "under_16_gib": {True: "yes", False: "no", None: "not measured"}[
                                      build["under_16_gib"]]}
        ratios["way %s" % way] = run["built"]["index_bytes_per_text_byte"]
    controls = {"corpus_controls_by_way": controls_by_way, "rg": "not run", "mcp_one_call": None}
    for run in runs:
        if run["check"]:
            controls["rg"], controls["mcp_one_call"] = run["check"]["rg"], run["check"]["mcp"]
        if run["control"]:
            control = run["control"]
            controls["fts5"] = {
                "run": run["name"], "settings": control["settings"], "build": control["build"],
                "found_by_kind": hk.figures(control["checks"]),
                "citations_unreadable": sum(len(c["citation_unreadable"]) for c in control["checks"]),
                "query_seconds_p50": control["query_seconds_p50"], "query_seconds_p95": control["query_seconds_p95"]}
    if oracle:
        controls["direct_search_no_index"] = {"questions": oracle["compared"], "differ": oracle["differ"],
                                              "seconds_p50": hl.percentile(oracle["seconds"], 0.5),
                                              "seconds_max": max(oracle["seconds"])}
    unmeasured = list(hs.ALWAYS_UNMEASURED) + [
        "swap growth", "power mode", "energy",
        "the free space before and after readers close (no reader was held open across a batch)",
        "the engine's own part of way a's footprint: one process holds the host's request and the engine, and they "
        "cannot be told apart inside it"]
    if not load_rows:
        unmeasured.append("load: no named run has a load step")
    if between is None:
        unmeasured.append("the comparison of way a against way b: not both ways have a check of the whole stage")
    if oracle is None:
        unmeasured.append("the comparison of way b against the search without an index: %s"
                          % (stopped_oracle or "no check of way b was named"))
    unmeasured += ["the gates on answers: %s" % w for w in unjudged]
    unmeasured += ["way %s: %s" % (way, reason) for way, reason in sorted(not_run.items())]
    serve = next((r["load"]["extra"] for r in runs if r["load"]), {})
    mb = common.stage_bytes(stage, scale)
    mark = "%s, the ladder's first step" % "100 MB" if stage == "100MB" else "%s, a stage of the ladder" % stage
    if scale != 1:
        mark = "a test at %d bytes, not a stage" % mb
    way_a = by_way.get("a")
    complete = bool(way_a) and way_a["built"]["build"]["status"] == "done" and not [
        m for m in missing if m.startswith("way a")]
    return {
        "form": "ladder-report-v2", "stage": stage, "mark": mark, "commands": commands,
        "commit": primary["built"]["commit"],
        "binaries": {"searchd_sha256": settings["searchd_sha256"], "library_sha256": settings["lib_sha256"]},
        "machine": _machine(loads),
        "corpus": {"seed": corpus.header["seed"], "generator_version": corpus.header["generator_version"],
                   "manifest_sha256": corpus.manifest_sha256, "needles_sha256": corpus.needles_sha256,
                   "track_shares": corpus.header["track_shares"], "made_by_commit": corpus.header["commit"],
                   "python_version": corpus.header.get("python_version", "unknown"),
                   "validator_seconds": primary["validate"]["seconds"],
                   "validator_peak_footprint_bytes": primary["validate"]["peak_footprint_bytes"]},
        "counts": {"files_offered": len(offered), "bytes_offered": sum(f.bytes for f in offered),
                   "files_indexed": len(indexed), "bytes_indexed": sum(eligible.get(p, 0) for p in indexed),
                   "files_waiting": len(waiting), "bytes_waiting": sum(eligible[p] for p in waiting),
                   "files_left_out": len(reasons), "left_out_by_reason": by_reason},
        "builds": builds, "load": load_rows, "gates_at_zero": gates,
        "figures": {"found_by_kind_serve": found, "exact_plan": exact, "serve": serve, "memory": memory,
                    "index_bytes_per_text_byte": ratios,
                    "both_places_in_first_ten": hk.both_places(checks), "two_places": ranked, "deep_answers": deep,
                    "kinds_by_sort": {sort: sorted(k for k in kinds if hk.sort_of(k) == sort)
                                      for sort in hk.WORDS},
                    "unanswerable_questions_that_got_results": sum(
                        1 for c in checks if c["kind"] == "unanswerable" and c["results"])},
        "controls": controls,
        "unmeasured": unmeasured,
        "plan_gates": [
            gate("complete ingest", ("pass" if complete else "fail") if way_a else "not run",
                 "way a: every eligible file indexed or named" if complete else
                 "way a: %s" % way_a["built"]["build"]["reason"] if way_a else
                 "way a: %s" % not_run.get("a", "no run of way a was named")),
            gate("correctness", verdict, why),
            gate("stable updates", "not run", "no update arm"),
            gate("resource safety", "reported (no gate yet)", "peaks, the 16 GiB answer and forecasts by build"),
            gate("build", "reported (no gate yet)", "seconds per batch are in the builds"),
            gate("search", "reported (no gate yet)" if load_rows else "not run", "the load table"),
            gate("relevance", "reported (no gate yet)", "FTS5 beside it; no margin is fixed"),
            gate("llm utility", "not run", "no model before the report on 1 GB"),
            gate("efficiency", "not run", "no cost per grounded answer without a model"),
            gate("durability", "not run", "the engine's conformance suites are not run by the harness")]}


def step_report(args, root: Path, run_dir: Path) -> None:
    _refuse_output(run_dir, "report")
    runs = gather(root, [args.run] + args.with_runs)
    not_run = dict(args.not_run)
    for way in not_run:
        if way not in ("a", "b", "c") or way in [r["settings"]["way"] for r in runs]:
            raise common.Refused("--not-run takes a way (a, b or c) that no named run built by")
    data, page = hrep.write(assemble(root, runs, not_run), run_dir / "report", root)
    print("written: report/%s and report/%s of run %s under LADDER_ROOT" % (data.name, page.name, args.run))


def parser() -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(description="Run one stage of the ladder, one step at a time.")
    out.add_argument("step", choices=STEPS)
    out.add_argument("--root", help="the scratch root (or LADDER_ROOT)")
    out.add_argument("--run", required=True, help="the run's name; a run builds by one way")
    out.add_argument("--with", dest="with_runs", nargs="+", default=[], help="report: further runs of the stage")
    out.add_argument("--init-root", action="store_true", help="corpus: mark a new or empty folder as the root")
    out.add_argument("--not-run", nargs=2, action="append", default=[], metavar=("WAY", "REASON"),
                     help="report: a way that was not run, and why, in words")
    setup = out.add_argument_group("settings, given to `corpus` only")
    setup.add_argument("--stage", choices=[name for name, _ in common.STAGES])
    setup.add_argument("--way", choices=("a", "b", "c"))
    setup.add_argument("--searchd", type=Path)
    setup.add_argument("--lib", type=Path)
    setup.add_argument("--two-facts", action="store_true", help="plant the kinds of two different facts too")
    setup.add_argument("--seed", type=int, default=gen_corpus.SEED)
    setup.add_argument("--rare-share", type=float, default=gen_corpus.RARE_SHARE)
    setup.add_argument("--scale", type=int, default=1, help="divide all sizes (tests only)")
    setup.add_argument("--vocabulary", type=int, default=0, help="size of the word table (tests only)")
    setup.add_argument("--batch-bytes", type=int, default=hb.BATCH_CAP, help="way a")
    setup.add_argument("--control-limit", type=int, help="way c's --max-total-bytes (default: the engine's)")
    setup.add_argument("--max-total-bytes", type=int, help="way b's limit (default: a little over the corpus)")
    setup.add_argument("--memory-line", type=int, default=hb.MEMORY_LINE, help="bytes of physical footprint")
    setup.add_argument("--process-timeout", type=float, default=hb.TIMEOUT_S, help="seconds for one engine process")
    setup.add_argument("--index-ratio", type=float, help="index bytes for each byte of text, as measured before")
    setup.add_argument("--ratio-measured-at", help="where that ratio was measured")
    setup.add_argument("--rates", type=float, nargs="+", default=[10.0, 100.0])
    setup.add_argument("--seconds", type=float, default=60.0, help="of load at each rate")
    setup.add_argument("--library-seconds", type=float, default=20.0)
    setup.add_argument("--oracle-per-kind", type=int, help="questions of each kind without an index")
    return out


@contextlib.contextmanager
def _ending_on_signals():
    """SIGTERM, SIGINT and SIGHUP raise `Ended`, so that every child is ended on the way out."""
    def end(number, _frame):
        raise common.Ended(signal.Signals(number).name)

    before = {n: signal.signal(n, end) for n in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    try:
        yield
    finally:
        for number, handler in before.items():
            signal.signal(number, handler)


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        root = common.resolve_root(args.root)
        if args.init_root:
            common.init_root(root)
        common.require_marker(root)
        run_dir = run_dir_of(root, args.run)
        given = [a for a in (sys.argv[1:] if argv is None else argv) if a.startswith("--")]
        if args.step != "corpus":
            allowed = ("--root", "--run", "--with", "--not-run") if args.step == "report" else ("--root", "--run")
            other = [a for a in given if a.split("=")[0] not in allowed]
            if other:
                raise common.Refused("`%s` takes no %s: the settings are the run's" % (args.step, " ".join(other)))
        with common.lock(root), _ending_on_signals():
            {"corpus": step_corpus, "validate": step_validate, "build": step_build, "check": step_check,
             "load": step_load, "control": step_control, "report": step_report}[args.step](args, root, run_dir)
    except common.Ended as exc:
        print("ended by %s; its child processes were ended first" % exc, file=sys.stderr)
        return 3
    except common.Refused as exc:
        print("refused: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
