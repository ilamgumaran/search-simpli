"""The build runner: three named ways of writing, fixed before the run, every byte written counted (S9-T27).

a  batches named by a host: `ss_apply_changes` through the library, keep_generations 2, each batch at most 512 MiB.
b  one bulk build: `searchd index` with `--max-total-bytes` raised openly.
c  the folder command at its default limit (or a lower one given openly), run again and again: a control that is
   expected to stand still, and is reported as no progress.

A run that indexes no new byte while bytes are still owed has failed. `ss_apply_changes` does not say what it
pruned, so the folder is listed before and after each batch. A build whose physical footprint passes the memory line
is killed and reported as stopped at the memory line.

The folder command names no reason for a file in its first summary line, so ways b and c end with one more run of it
with `--update` over the finished index (the reasons call), whose report gives them; it is counted like any run.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import common
import harness_forecast as hfc
import harness_sampler as hs
from harness_apply_child import ROOT_ID

CHILD = Path(__file__).resolve().parent / "harness_apply_child.py"
BATCH_CAP = 512 * 1024 * 1024  # the engine's default per request; never raised here
CHANGES_CAP = 10_000
WAY_NAMES = {"a": "batches named by a host (ss_apply_changes, keep_generations 2)",
             "b": "one bulk build (searchd index, --max-total-bytes raised)",
             "c": "the folder command at a limit, run again and again (control)"}


MEMORY_LINE = 24 * 1024 ** 3  # the default line; a run's own is in its settings
LAPTOP_BYTES = 16 * 1024 ** 3  # the memory of the laptop the plan names
TIMEOUT_S = 6 * 3600  # one engine process
STOPPED = "stopped at the memory line"


class BuildError(RuntimeError):
    pass


def batches(files: list, batch_bytes: int = BATCH_CAP, max_changes: int = CHANGES_CAP) -> list:
    """Split the files (each with `.bytes`) into batches in order. The cap is never above the engine's default."""
    if batch_bytes > BATCH_CAP:
        raise BuildError("a batch of way a is never larger than %d bytes" % BATCH_CAP)
    out, current, size = [], [], 0
    for line in files:
        if current and (size + line.bytes > batch_bytes or len(current) >= max_changes):
            out.append(current)
            current, size = [], 0
        current.append(line)
        size += line.bytes
    if current:
        out.append(current)
    return out


def generation_bytes(files: dict, generation: int) -> int:
    marker = "-%d." % generation
    return sum(size for name, (size, _m) in files.items() if marker in name)


def written_of(before: dict, after: dict) -> dict:
    """What the two listings show: the bytes of files created or changed, and those removed (pruned)."""
    new = sum(size for name, (size, mtime) in after.items() if before.get(name) != (size, mtime))
    gone = [name for name in before if name not in after]
    return {"listing_written_bytes": new, "pruned_files": len(gone),
            "pruned_bytes": sum(before[name][0] for name in gone)}


def list_files(searchd: Path, index: Path, timeout_s: float = TIMEOUT_S) -> dict:
    """path -> passages of the files the index holds as indexed, by `searchd list-files --json`, every page."""
    out, cursor = {}, None
    while True:
        argv = [str(searchd), "list-files", str(index), "--page-size", "1000", "--json"]
        if cursor:
            argv += ["--cursor", cursor]
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout_s, env=hs.mb.clean_env())
        if done.returncode != 0:
            raise BuildError("list-files failed: %s" % done.stderr.strip()[:300])
        page = json.loads(done.stdout)
        out.update({f["path"]: f.get("chunks", 0) for f in page["files"] if f.get("status", "indexed") == "indexed"})
        cursor = page.get("next_cursor")
        if not cursor:
            return out


def _row(number, offered, new_bytes, files, passages, costs, before, after, generation,
         request_bytes: int = None) -> dict:
    shown = written_of(before, after)
    logical = costs.get("written_bytes_logical")
    return {"batch": number, "offered_bytes": offered, "new_indexed_bytes": new_bytes, "files": files,
            "passages": passages, "generation": generation,
            "generation_bytes": generation_bytes(after, generation) if generation else None,
            "scratch_peak_bytes": costs.get("peak_scratch_bytes"), "folder_peak_bytes": costs.get("peak_disk_bytes"),
            "written_system_logical_bytes": logical, "written_system_device_bytes": costs.get("written_bytes_device"),
            "written_listing_bytes": shown["listing_written_bytes"],
            "written_counted_bytes": max(shown["listing_written_bytes"], logical or 0),
            "pruned_files": shown["pruned_files"], "pruned_bytes": shown["pruned_bytes"],
            "peak_footprint_bytes": costs.get("peak_footprint_bytes"), "seconds": costs.get("seconds"),
            "cpu_seconds": costs.get("cpu_seconds"), "request_bytes": request_bytes}


def _end(way: str, rows: list, status: str, reason: str, indexed: set, owed_bytes: int, left_out: dict,
         forecast: dict, extra: dict = None) -> dict:
    extra = dict(extra or {})
    others = [extra["reasons_call"]] if extra.get("reasons_call") else []
    written = sum(r["written_counted_bytes"] for r in rows + others)
    peak = max([r["folder_peak_bytes"] or 0 for r in rows + others] or [0])
    footprints = [r["peak_footprint_bytes"] for r in rows + others if r["peak_footprint_bytes"] is not None]
    highest = max(footprints) if footprints else None
    small = hfc.check_forecast(forecast, peak, written) if forecast else []
    if small and status == "done":
        status, reason = "failed", "; ".join(small)
    out = {"way": way, "name": WAY_NAMES[way], "status": status, "reason": reason, "rows": rows,
           "indexed_files": len(indexed), "indexed_paths": sorted(indexed), "owed_bytes_left": owed_bytes,
           "left_out": left_out, "written_total_bytes": written, "peak_folder_bytes": peak, "forecast": forecast,
           "forecast_too_small": small, "highest_footprint_bytes": highest,
           "under_16_gib": None if highest is None else highest < LAPTOP_BYTES}
    out.update(extra)
    return out


def _stop_of(batch: int, rows: list, costs: dict, memory_line: int) -> dict:
    return {"batch": batch, "indexed_bytes": sum(r["new_indexed_bytes"] for r in rows),
            "highest_footprint_bytes": costs.get("peak_footprint_bytes"), "memory_line_bytes": memory_line}


def run_way_a(lib: Path, searchd: Path, index: Path, corpus: Path, files: list, eligible: dict, labels: dict,
              run_dir: Path, batch_bytes: int = BATCH_CAP, forecast: dict = None, filename_index: bool = True,
              root: Path = None, memory_line: int = MEMORY_LINE, timeout_s: float = TIMEOUT_S) -> dict:
    """`files`: every manifest line offered; `eligible`: path -> bytes of those owed."""
    index.mkdir(parents=True)
    owed = dict(eligible)
    indexed, rows, left_out = set(), [], {}
    options = {"keep_generations": 2, "filename_index": filename_index}
    groups = batches(files, batch_bytes)
    status, reason, stopped = "done", "", None
    for number, group in enumerate(groups, 1):
        if root is not None and forecast is not None:
            common.check_start(root, forecast["peak_disk_bytes"],
                               max(0, forecast["written_bytes"] - sum(r["written_counted_bytes"] for r in rows)))
        spec = run_dir / ("batch-%s-%04d.json" % (index.name, number))
        with open(spec, "x", encoding="utf-8") as handle:
            json.dump({"lib": str(lib), "index": str(index), "corpus": str(corpus), "options": options,
                       "files": [[f.path, list(labels.get(f.path, ()))] for f in group]}, handle)
        before = hs.listing(index)
        costs = hs.run_sampled([sys.executable, CHILD, spec], run_dir, folders=[index], timeout_s=timeout_s,
                               memory_line=memory_line)
        after = hs.listing(index)
        offered = sum(f.bytes for f in group)
        if costs.get("stopped_at_memory_line"):
            stopped = _stop_of(number, rows, costs, memory_line)
            rows.append(_row(number, offered, 0, 0, None, costs, before, after, None))
            status, reason = STOPPED, "batch %d passed the memory line" % number
            break
        try:
            report = json.loads(costs["stdout"].strip().splitlines()[-1])
        except (IndexError, ValueError):
            report = {"error": "no report (exit %s): %s" % (costs["returncode"], costs["stderr"][-300:])}
        if "error" in report:
            rows.append(_row(number, offered, 0, 0, None, costs, before, after, None))
            status, reason = "failed", "batch %d: %s" % (number, report["error"])
            break
        refused = {}
        for key, why in (("too_large_paths", "too_large"), ("unreadable_paths", "unreadable"),
                         ("budget_exhausted_paths", "over_batch_budget")):
            for ref in report.get(key, []):
                refused[ref["path"]] = why
        for ref in report.get("rejected", []):
            refused[ref["path"]] = ref["reason"]
        for path in report.get("host_left_out", []):
            refused[path] = "left_out_by_host"
        left_out.update(refused)
        new = [f for f in group if f.path not in refused and f.path not in indexed]
        new_bytes = sum(f.bytes for f in new)
        indexed.update(f.path for f in new)
        rows.append(_row(number, offered, new_bytes, len(new), report.get("documents"), costs, before, after,
                         report.get("generation"), report.get("request_bytes")))
        for f in new:
            owed.pop(f.path, None)
        if new_bytes == 0 and owed:
            status, reason = "failed", "no progress: batch %d indexed no new byte while bytes were owed" % number
            break
    if status == "done" and owed:
        status, reason = "failed", "%d eligible files were not indexed" % len(owed)
    return _end("a", rows, status, reason, indexed, sum(owed.values()), left_out, forecast,
                {"batch_bytes": batch_bytes, "batches_planned": len(groups), "options": options,
                 "root_id": ROOT_ID, "stopped": stopped, "control_passages": {}, "not_read": None})


def _folder_run(searchd: Path, corpus: Path, index: Path, run_dir: Path, args: list,
                memory_line: int = MEMORY_LINE, timeout_s: float = TIMEOUT_S) -> tuple:
    before = hs.listing(index) if index.exists() else {}
    costs = hs.run_sampled([searchd, "index", corpus, "--out", index] + args, run_dir, folders=[index],
                           timeout_s=timeout_s, memory_line=memory_line)
    after = hs.listing(index) if index.exists() else {}
    if costs["returncode"] != 0 and not costs.get("stopped_at_memory_line"):
        raise BuildError("searchd index failed: %s" % costs["stderr"][-300:])
    return costs, before, after


def _generation_of(listing: dict) -> int:
    found = [int(name.split("-")[-1].split(".")[0]) for name in listing
             if hs.kind_of(name) == "documents"]
    return max(found) if found else 0


def _reasons_of(report: dict) -> tuple:
    """path -> reason and kind -> count, of a `searchd index --update` report."""
    reasons = {path: "too_large" for path in report.get("too_large_paths", [])}
    reasons.update({path: "unreadable" for path in report.get("unreadable_paths", [])})
    return reasons, dict(report.get("not_read", {}))


def _last_json(text: str) -> dict:
    return json.loads(text.strip().splitlines()[-1])


def _reasons_call(searchd, corpus, index, run_dir, args, indexed, sizes, memory_line, timeout_s) -> tuple:
    """One more run with --update over the finished index: (the run's row, its report or None if it was stopped)."""
    costs, before, after = _folder_run(searchd, corpus, index, run_dir, args + ["--update"], memory_line, timeout_s)
    row = _row(0, sum(sizes.values()), 0, len(indexed), sum(indexed.values()), costs, before, after,
               _generation_of(after))
    if costs.get("stopped_at_memory_line"):
        return row, None
    report = _last_json(costs["stdout"])
    row["published"] = report.get("published", True)
    return row, report


def run_way_b(searchd: Path, index: Path, corpus: Path, eligible: dict, sizes: dict, run_dir: Path,
              max_total_bytes: int, forecast: dict = None, filename_index: bool = True,
              memory_line: int = MEMORY_LINE, timeout_s: float = TIMEOUT_S) -> dict:
    args = ["--max-total-bytes", str(max_total_bytes), "--keep-generations", "2"]
    if filename_index:
        args.append("--filename-index")
    costs, before, after = _folder_run(searchd, corpus, index, run_dir, args, memory_line, timeout_s)
    extra = {"max_total_bytes": max_total_bytes, "arguments": args, "report_line": costs["stdout"].strip(),
             "stopped": None, "control_passages": {}, "not_read": None, "reasons_call": None}
    if costs.get("stopped_at_memory_line"):
        extra["stopped"] = _stop_of(1, [], costs, memory_line)
        rows = [_row(1, sum(sizes.values()), 0, 0, None, costs, before, after, None)]
        return _end("b", rows, STOPPED, "the build passed the memory line", {}, sum(eligible.values()), {},
                    forecast, extra)
    indexed = list_files(searchd, index, timeout_s)
    new_bytes = sum(sizes[p] for p in indexed)
    rows = [_row(1, sum(sizes.values()), new_bytes, len(indexed), sum(indexed.values()), costs, before, after,
                 _generation_of(after))]
    owed = {p: s for p, s in eligible.items() if p not in indexed}
    status, reason = ("done", "") if not owed else ("failed", "%d eligible files were not indexed" % len(owed))
    row, report = _reasons_call(searchd, corpus, index, run_dir, args, indexed, sizes, memory_line, timeout_s)
    left_out = {}
    extra["reasons_call"] = row
    if report is None:
        extra["stopped"] = _stop_of(1, rows, {"peak_footprint_bytes": row["peak_footprint_bytes"]}, memory_line)
        status, reason = STOPPED, "the reasons call passed the memory line"
    else:
        left_out, extra["not_read"] = _reasons_of(report)
    extra["control_passages"] = {p: n for p, n in indexed.items() if p not in eligible}
    return _end("b", rows, status, reason, indexed, sum(owed.values()), left_out, forecast, extra)


def run_way_c(searchd: Path, index: Path, corpus: Path, eligible: dict, sizes: dict, run_dir: Path,
              limit_bytes: int = None, forecast: dict = None, max_runs: int = 5,
              filename_index: bool = True, memory_line: int = MEMORY_LINE, timeout_s: float = TIMEOUT_S) -> dict:
    """The folder command again and again. A run that indexes no new byte with bytes owed ends it: no progress."""
    args = ["--keep-generations", "2"]
    if limit_bytes is not None:
        args += ["--max-total-bytes", str(limit_bytes)]
    if filename_index:
        args.append("--filename-index")
    indexed, rows, stopped, last = {}, [], None, None
    status, reason = "failed", "still owed after %d runs" % max_runs
    for number in range(1, max_runs + 1):
        costs, before, after = _folder_run(searchd, corpus, index, run_dir,
                                           args + ([] if number == 1 else ["--update"]), memory_line, timeout_s)
        if costs.get("stopped_at_memory_line"):
            stopped = _stop_of(number, rows, costs, memory_line)
            rows.append(_row(number, sum(sizes.values()), 0, len(indexed), None, costs, before, after, None))
            status, reason = STOPPED, "run %d passed the memory line" % number
            break
        now = list_files(searchd, index, timeout_s)
        new_bytes = sum(sizes[p] for p in set(now) - set(indexed))
        indexed = now
        rows.append(_row(number, sum(sizes.values()), new_bytes, len(now), sum(now.values()), costs, before, after,
                         _generation_of(after)))
        last = _last_json(costs["stdout"]) if number > 1 else None
        owed = {p: s for p, s in eligible.items() if p not in indexed}
        if not owed:
            status, reason = "done", ""
            break
        if new_bytes == 0:
            status, reason = "failed", "no progress: run %d indexed no new byte with %d files owed" % (number,
                                                                                                    len(owed))
            break
    owed = {p: s for p, s in eligible.items() if p not in indexed}
    extra = {"limit_bytes": limit_bytes, "arguments": args, "stopped": stopped, "control_passages": {},
             "not_read": None, "reasons_call": None}
    if last is None and status != STOPPED:
        extra["reasons_call"], last = _reasons_call(searchd, corpus, index, run_dir, args, indexed, sizes,
                                                    memory_line, timeout_s)
        if last is None:
            extra["stopped"] = _stop_of(len(rows), rows, {"peak_footprint_bytes":
                                        extra["reasons_call"]["peak_footprint_bytes"]}, memory_line)
            status, reason = STOPPED, "the reasons call passed the memory line"
    left_out = {}
    if last is not None:
        left_out, extra["not_read"] = _reasons_of(last)
    extra["control_passages"] = {p: n for p, n in indexed.items() if p not in eligible}
    return _end("c", rows, status, reason, indexed, sum(owed.values()), left_out, forecast, extra)
