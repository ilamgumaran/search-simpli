#!/usr/bin/env python3
"""The measured baseline (S7-T3): what today's `searchd` costs, measured from outside the process.

    measured_baseline.py --searchd PATH --scratch DIR [--out DIR] [--quick] [--cells PATTERN[,PATTERN...]]
                         [--rerun-trials] [--rerun-loaded] [--sample-searchd PATH] [--load-limit 2.0] [--list] [--make-folders]
                         [--force] [--clean]

Standard library only. `searchd` (built `zig build -Doptimize=ReleaseFast`) is started as a child process; every child
has a time limit and is waited for; nothing is left running. No engine code is changed.

What is measured, per cell (a cell is one row of a table, see `--list` for all of them):

- `build`   `searchd index FOLDER --out DIR`, a fresh directory each run.
- `update`  `searchd index FOLDER --out DIR --update` on a fresh copy of the same starting index each run, after the
            folder was changed in one way (one changed file, 1 % changed, 1 % deleted, one renamed, 1 % renamed,
            nothing). The folder is put back after the run.
- `apply`, `applyserve`  the path of a host that hands the engine the changes itself: `searchd apply DIR --changes
            FILE` (the harness writes the request file; its size is in the cell), and one `apply_changes` request to
            `searchd serve --allow-write`; one changed file, 1 % changed, 1 % deleted.
- `keepgen` `index --update --keep-generations 1`, one cell.
- `answer`  one band of requests (grouped by the number of files that hold the word) on one folder, in one way:
            `query` (a new process per request, with an index), `search` (a new process per request, no index),
            `serve-<tool>` (one `searchd serve`, timed per request at the client after one unmeasured request).
- `start`   `searchd --help` 30 times: the cost of starting a process, printed beside the one-process-per-request tables.
- `sharing` after one `index --update` (one changed file; nothing changed) on the 10,000 and 100,000-file folders: how
            much of each new section file the old generation shares by a common prefix and suffix, which sections are
            byte-identical.
- Warm (ruling 22): before each timed update/apply/keep-generations run the cloned index and the changed files are read
  once (unmeasured); before the timed requests of a `query` or no-index `search` cell one unmeasured request of the same
  kind is sent, before a build the folder is read; every run records the storage bytes read (macOS counter) and a cell
  whose median read exceeds 5 % of its index directory (or source folder) and 64 KiB is marked NOT WARM. Nothing here
  empties the file cache.
- `sample`  macOS `sample` on a ReleaseSafe build made only for sampling (`--sample-searchd`), three samples per case.

How each measure is taken (the document `docs/measured-baseline.md` has the reasons and the limits):

- wall time: this process's monotonic clock, from the start of the child to its exit (kqueue `NOTE_EXIT` on macOS,
  so the clock stops at the exit and not when this process gets round to it); for `serve`, per request, from the
  write of the request line to the end of the response line.
- CPU time and peak memory: `wait4`'s resource usage of that child alone (`ru_utime`, `ru_stime`, `ru_maxrss`: the
  peak resident set; bytes on macOS, kilobytes on Linux, converted here).
- bytes read from and written to storage, and bytes the process asked to write: on macOS, `proc_pid_rusage` flavour
  RUSAGE_INFO_V4 read from the exited, not yet reaped child (`ri_diskio_bytesread`, `ri_diskio_byteswritten`,
  `ri_logical_writes`). They count what reached or came from the storage device, so a warm file cache reads as
  nearly zero bytes read; "bytes the process asked to read" is not measured. Elsewhere: "not measured on this
  platform". `ru_inblock`/`ru_oublock` are recorded but are zero on macOS.
- bytes written to the index: the bytes of the files an operation created or changed in the index directory
  (before/after listing of name, size, modification time): needs no counter.

A cell is labelled `baseline` if the 1-minute load average is below `--load-limit` (2.0) at its start and at its end,
`loaded` if it is below 7.0 at both ends, else `trial` (kept, rerun with `--rerun-trials`; `--rerun-loaded` reruns the
loaded ones too). The tables print baseline and loaded cells, each table headed by its counts and load range. Each cell
records the two busiest other processes (name and CPU share) at its start. `--quick` (tiny folders,
two runs) labels every cell `quick`.
"""

from __future__ import annotations

import argparse
import ctypes
import fnmatch
import hashlib
import json
import math
import os
import platform
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

SCHEMA = "measured-baseline-v1"
CAP_BYTES = 10 * 1024 * 1024
SERVE_TOP_K = 10
TIME_LIMITS = {"build": 1800, "update": 900, "request": 300, "serve": 1800, "slices": 1800, "check": 3600}

FOLDERS = ("f1000", "f10000", "f100000", "heavy", "judged-text", "judged-local")
GENERATED = ("f1000", "f10000", "f100000", "heavy")
FULL_COUNTS = {"f1000": 1000, "f10000": 10000, "f100000": 100000, "heavy": 10000}
QUICK_COUNTS = {"f1000": 40, "f10000": 60, "f100000": 80, "heavy": 150}
UPDATE_FOLDERS = ("f10000", "f100000", "heavy")
UPDATE_OPS = ("nothing", "one-small", "one-large", "pct-change", "pct-delete", "one-rename", "pct-rename")
# Request bands (ruling 15): a request is grouped by the number of files that hold its word, never by a name.
BANDS = ("in-1-file", "in-2-to-0.5pct", "in-0.5-to-10pct", "in-over-10pct", "in-no-file", "phrase", "never-together")
BAND_TITLES = {"in-1-file": "word in 1 file", "in-2-to-0.5pct": "word in 2 files up to 0.5 % of the folder",
               "in-0.5-to-10pct": "word in above 0.5 % up to 10 % of the folder",
               "in-over-10pct": "word in above 10 % of the folder", "in-no-file": "word in no file",
               "phrase": "two-word phrase that occurs", "never-together": "two words that never share a file"}
UPDATE_PATHS = ("update", "apply", "applyserve")
HOST_OPS = ("one-small", "pct-change", "pct-delete")  # what a host that hands over the changes itself is measured on
SAMPLE_CASES = (("judged-local", "serve-search"), ("judged-local", "serve-scan"), ("judged-local", "direct-search"),
                ("judged-text", "serve-search"))
LOADED_LIMIT = 7.0  # ruling 21: from LOAD_LIMIT up to this at both ends the label is `loaded`; at or above it, `trial`
LOAD_LIMIT = 2.0  # a cell is a baseline cell only if the 1-minute load average is below this at its start and its end
NO_INDEX_CAP = 5  # ruling 14: no-index `search` on the 100,000-file folder runs this many requests per band
SCAN_SERVE_MIN = 100  # ruling 14: `serve` `scan` runs this many requests everywhere
VOCABULARY_POOL = 110 ** 3
WARM_SHARE = 0.05  # ruling 22: a cell is "not warm" if its runs' median storage read exceeds this share of ...
WARM_FLOOR = 64 * 1024  # ... its reference size (and this many bytes)
START_RUNS = 30  # the process-start cell: `searchd --help`, a call that does no work
SYSTEM_PREFIXES = ("/System/", "/usr/libexec/", "/usr/sbin/", "/sbin/")  # ruling 31: only these are named
SHARING_POSITION_OPS = ("first-file", "middle-file", "last-file")  # ruling 32: where the changed file sorts
GROWTH_UPDATES = 10  # ruling 33: one-file updates through `searchd apply`, one after the other
FLOOR_REQUESTS = 400
SHARING_FOLDERS = ("f10000", "f100000")
ENGINES = ("searchd", "fts5", "fts5-nosync", "fts5-tamil")  # S7-T4 ruling 22: `--engines`; the default is `searchd` alone
COMPARED_UPDATE_FOLDERS = ("judged-text", "judged-local")  # the comparison also updates the two judged folders
COMPARED_UPDATE_OPS = ("nothing", "one-small", "pct-change", "pct-delete", "one-rename")
JUDGED_FOLDERS = ("judged-text", "judged-local")
# (label, mode, keep_generations): the library keeps every generation unless told how many to keep; the `-keep2` cells
# tell it to keep 2, as the consumer application does (S7-T4 ruling 37)
SLICE_MODES = (("searchd-kept", "library-kept", None), ("searchd-reopened", "library-reopened", None),
               ("searchd-kept-keep2", "library-kept", 2), ("searchd-reopened-keep2", "library-reopened", 2),
               ("fts5", "fts5", None))
SLICE_SHAPE = {"full": {"slices": 12, "files": 2000, "runs": 3}, "quick": {"slices": 3, "files": 50, "runs": 2}}
LIBRARY_DEFAULT = ROOT / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
TAMIL_NOTES = {"fts5": "Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments",
               "fts5-nosync": "Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments",
               "fts5-tamil": "Tamil marks are token characters here: words whole, composed and decomposed forms differ"}
PASSAGE_CHECK_LIMIT = 2 * 1024 ** 3  # a check child whose peak passes this is flagged in its cell (the 2 GB rule)
READER_LIMIT_BYTES = 96 * 1024 * 1024  # the documents and source sections' bytes above which the reader is not used
SHARING_OPS = ("one-small", "nothing")

CHILD_STARTS = [0]  # every child process this module starts counts here (a test reads it)


# ----------------------------------------------------------------------------------------------------------------
# Arithmetic
# ----------------------------------------------------------------------------------------------------------------

def percentile(values, fraction: float) -> float:
    """Nearest rank: the value at rank ceil(fraction * n) of the sorted values (as scripts/mcp_overhead.py does)."""
    if not values:
        raise ValueError("percentile of no values")
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def summarize(values) -> dict:
    values = list(values)
    if not values:
        return {"n": 0}
    return {"n": len(values), "p50": percentile(values, 0.5), "p95": percentile(values, 0.95),
            "min": min(values), "max": max(values)}


# ----------------------------------------------------------------------------------------------------------------
# Children
# ----------------------------------------------------------------------------------------------------------------

def clean_env() -> dict:
    env = dict(os.environ)
    env.pop("SEARCH_SIMPLI_LIBRARY_PATH", None)
    return env


class _RusageV4(ctypes.Structure):
    _fields_ = [("ri_uuid", ctypes.c_ubyte * 16)] + [(name, ctypes.c_uint64) for name in (
        "ri_user_time", "ri_system_time", "ri_pkg_idle_wkups", "ri_interrupt_wkups", "ri_pageins", "ri_wired_size",
        "ri_resident_size", "ri_phys_footprint", "ri_proc_start_abstime", "ri_proc_exit_abstime",
        "ri_child_user_time", "ri_child_system_time", "ri_child_pkg_idle_wkups", "ri_child_interrupt_wkups",
        "ri_child_pageins", "ri_child_elapsed_abstime", "ri_diskio_bytesread", "ri_diskio_byteswritten",
        "ri_cpu_time_qos_default", "ri_cpu_time_qos_maintenance", "ri_cpu_time_qos_background",
        "ri_cpu_time_qos_utility", "ri_cpu_time_qos_legacy", "ri_cpu_time_qos_user_initiated",
        "ri_cpu_time_qos_user_interactive", "ri_billed_system_time", "ri_serviced_system_time",
        "ri_logical_writes", "ri_lifetime_max_phys_footprint", "ri_instructions", "ri_cycles",
        "ri_billed_energy", "ri_serviced_energy", "ri_interval_max_phys_footprint", "ri_runnable_time")]


_LIBPROC = None
NOT_MEASURED_DISK = "not measured on this platform (needs macOS proc_pid_rusage)"


def _libproc():
    global _LIBPROC
    if _LIBPROC is None:
        _LIBPROC = False
        if sys.platform == "darwin":
            try:
                import ctypes.util
                _LIBPROC = ctypes.CDLL(ctypes.util.find_library("proc"))
            except Exception:  # noqa: BLE001 - any failure to load means "not measured"
                _LIBPROC = False
    return _LIBPROC


def disk_counters(pid: int):
    """The macOS per-process counters of `pid` (alive or exited and not yet reaped), or None."""
    lib = _libproc()
    if not lib:
        return None
    info = _RusageV4()
    if lib.proc_pid_rusage(pid, 4, ctypes.byref(info)) != 0:
        return None
    return {"disk_read_bytes": info.ri_diskio_bytesread, "disk_written_bytes": info.ri_diskio_byteswritten,
            "logical_written_bytes": info.ri_logical_writes, "pageins": info.ri_pageins,
            "resident_bytes": info.ri_resident_size}


def wait_for_exit(pid: int) -> bool:
    """Block until `pid` has exited without reaping it (kqueue NOTE_EXIT); False where that does not exist."""
    if not hasattr(select, "kqueue"):
        return False
    queue = select.kqueue()
    try:
        event = select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD | select.KQ_EV_ONESHOT,
                              select.KQ_NOTE_EXIT)
        queue.control([event], 1, None)
    except OSError:
        pass  # already exited (a zombie): nothing to wait for
    finally:
        queue.close()
    return True


def maxrss_bytes(value: int) -> int:
    return value if sys.platform == "darwin" else value * 1024


def _kill_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def reap(proc: subprocess.Popen, timer, started: float, exit_clock: list) -> dict:
    """Wait for `proc` (the pipe or file ends are the caller's), return its usage. Never leaves it running."""
    try:
        exited = wait_for_exit(proc.pid)
        if exited:
            exit_clock.append(time.perf_counter())
        disk = disk_counters(proc.pid) if exited else None
        _, status, usage = os.wait4(proc.pid, 0)
    except BaseException:
        _kill_group(proc.pid)
        try:
            os.wait4(proc.pid, 0)
        except ChildProcessError:
            pass
        raise
    finally:
        timer.cancel()
    ended = exit_clock[0] if exit_clock else time.perf_counter()
    proc.returncode = os.waitstatus_to_exitcode(status)
    result = {"wall_ms": (ended - started) * 1000.0, "user_ms": usage.ru_utime * 1000.0,
              "sys_ms": usage.ru_stime * 1000.0, "maxrss_bytes": maxrss_bytes(usage.ru_maxrss),
              "inblock": usage.ru_inblock, "oublock": usage.ru_oublock, "returncode": proc.returncode}
    if disk is not None:
        result.update({k: v for k, v in disk.items() if k != "resident_bytes"})
    return result


def run_child(argv, timeout_s: float, cwd=None, keep_stdout: bool = False, tmp_dir=None) -> dict:
    """Run one child to its end or its time limit; stdout and stderr go to files (no pipe to fill).
    Result: wall_ms, user_ms, sys_ms, maxrss_bytes, disk counters (macOS), returncode, timed_out, stdout_bytes,
    and with keep_stdout the stdout text and stderr text."""
    CHILD_STARTS[0] += 1
    with tempfile.TemporaryFile(dir=tmp_dir) as out, tempfile.TemporaryFile(dir=tmp_dir) as err:
        started = time.perf_counter()
        proc = subprocess.Popen([str(a) for a in argv], stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                cwd=None if cwd is None else str(cwd), env=clean_env(), start_new_session=True)
        flag = {"timed_out": False}

        def expire() -> None:
            flag["timed_out"] = True
            _kill_group(proc.pid)

        timer = threading.Timer(timeout_s, expire)
        timer.daemon = True
        timer.start()
        result = reap(proc, timer, started, [])
        result["timed_out"] = flag["timed_out"]
        result["pid"] = proc.pid
        result["stdout_bytes"] = out.seek(0, os.SEEK_END)
        if keep_stdout:
            out.seek(0)
            err.seek(0)
            result["stdout"] = out.read().decode("utf-8", "replace")
            result["stderr"] = err.read().decode("utf-8", "replace")
    return result


def run_plain(argv, timeout_s: float = 3600, cwd=None) -> subprocess.CompletedProcess:
    """A helper child (a generator, a copy, a checker): output captured, a time limit, nothing left running."""
    CHILD_STARTS[0] += 1
    proc = subprocess.Popen([str(a) for a in argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, cwd=None if cwd is None else str(cwd), env=clean_env(),
                            start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _kill_group(proc.pid)
        out, err = proc.communicate()
        raise SystemExit("timed out after %s s: %s" % (timeout_s, argv[:3]))
    finally:
        _kill_group(proc.pid)
    return subprocess.CompletedProcess(argv, proc.returncode, out.decode("utf-8", "replace"),
                                       err.decode("utf-8", "replace"))


class ServeSession:
    """One `searchd serve INDEX`: newline-delimited JSON-RPC on pipes. `call` returns (microseconds, response line).
    The whole session has one time limit; `close` ends it and returns the child's usage."""

    def __init__(self, searchd: Path, index: Path, limit_s: float, extra_args=(), command=None):
        CHILD_STARTS[0] += 1
        self.started = time.perf_counter()
        argv = [str(a) for a in command] if command else [str(searchd), "serve", str(index), *extra_args]
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=clean_env(),
                                     start_new_session=True)
        self.timed_out = {"timed_out": False}

        def expire() -> None:
            self.timed_out["timed_out"] = True
            _kill_group(self.proc.pid)

        self.timer = threading.Timer(limit_s, expire)
        self.timer.daemon = True
        self.timer.start()
        self.counter = 0

    def call(self, method: str, params: dict):
        self.counter += 1
        line = (json.dumps({"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params},
                           ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        started = time.perf_counter_ns()
        try:
            self.proc.stdin.write(line)
            self.proc.stdin.flush()
            response = self.proc.stdout.readline()
        except (BrokenPipeError, OSError):  # the server exited: an empty response is counted as an error
            response = b""
        elapsed = (time.perf_counter_ns() - started) / 1000.0
        return elapsed, response

    def resident_bytes(self):
        info = disk_counters(self.proc.pid)
        return None if info is None else info["resident_bytes"]

    def close(self) -> dict:
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            result = reap(self.proc, self.timer, self.started, [])
        finally:
            self.proc.stdout.close()
        result["timed_out"] = self.timed_out["timed_out"]
        return result


# ----------------------------------------------------------------------------------------------------------------
# Folders
# ----------------------------------------------------------------------------------------------------------------

def vocabulary_for(count: int) -> int:
    """The vocabulary argument of scripts/gen_timing_corpus.py: 24 terms per file (its default, 24,000 at 1,000
    files), so a file's share of rare words stays the same at every size, up to the generator's pool of 110**3."""
    return min(VOCABULARY_POOL, max(1000, 24 * count))


def folder_stats(path: Path) -> dict:
    count, total, largest = 0, 0, 0
    for directory, _dirs, names in os.walk(str(path)):
        for name in names:
            size = os.lstat(os.path.join(directory, name)).st_size
            count += 1
            total += size
            largest = max(largest, size)
    return {"files": count, "bytes": total, "largest_file_bytes": largest}


class Workspace:
    """Where everything generated lives: DIR/folders, DIR/indexes, DIR/work (all under --scratch)."""

    def __init__(self, scratch: Path, quick: bool):
        self.root = Path(scratch).resolve() / ("quick" if quick else "full")
        self.quick = quick
        self.folders = self.root / "folders"
        self.indexes = self.root / "indexes"
        self.work = self.root / "work"
        self.tmp = self.root / "tmp"

    def prepare(self) -> None:
        for d in (self.folders, self.indexes, self.work, self.tmp):
            d.mkdir(parents=True, exist_ok=True)

    def folder(self, name: str) -> Path:
        return self.folders / name

    def stats_file(self, name: str) -> Path:
        return self.folders / (name + ".stats.json")

    def index(self, name: str, engine: str = "searchd") -> Path:
        return self.indexes / (name if engine == "searchd" else "%s-%s" % (engine, name))

    def inside(self, path: Path) -> Path:
        path = Path(path).resolve()
        if path != self.root and self.root not in path.parents:
            raise SystemExit("refusing to touch a path outside the scratch directory: %s" % path)
        return path

    def remove(self, path: Path) -> None:
        path = self.inside(path)
        if path.exists():
            restore_modes(path)
            shutil.rmtree(str(path))


def restore_modes(path: Path) -> None:
    """The judged local-context folder has files at mode 000: give them back a mode before a delete or a read."""
    for directory, dirs, names in os.walk(str(path)):
        for name in dirs + names:
            full = os.path.join(directory, name)
            try:
                if not os.path.islink(full):
                    os.chmod(full, 0o755 if os.path.isdir(full) else 0o644)
            except OSError:
                pass


def make_folder(ws: Workspace, name: str) -> dict:
    """Generate folder `name` (if its stats file is not there) and return its stats, with the generation time."""
    stats_path = ws.stats_file(name)
    if stats_path.exists():
        return json.loads(stats_path.read_text(encoding="utf-8"))
    target = ws.folder(name)
    ws.remove(target)
    python = sys.executable
    started = time.perf_counter()
    if name in GENERATED:
        count = (QUICK_COUNTS if ws.quick else FULL_COUNTS)[name]
        if name == "heavy":
            argv = [python, SCRIPTS / "gen_heavy_tail_corpus.py", target, count]
        else:  # positional arguments only: the script treats a first argument as the output directory
            argv = [python, SCRIPTS / "gen_timing_corpus.py", target, count, vocabulary_for(count)]
    elif name == "judged-text":
        argv = [python, SCRIPTS / "gen_text_search_corpus.py", target]
    elif name == "judged-local":
        argv = [python, SCRIPTS / "gen_local_context_corpus.py", target]
    else:
        raise SystemExit("unknown folder %s" % name)
    done = run_plain(argv)
    if done.returncode != 0:
        raise SystemExit("generator failed for %s: %s" % (name, done.stderr.strip()[-300:]))
    seconds = time.perf_counter() - started
    stats = folder_stats(target)  # the judged local folder keeps its two files at mode 000 (the engine must report them)
    stats.update({"name": name, "generation_seconds": round(seconds, 2),
                  "generator": argv[1].name, "arguments": [str(a) for a in argv[3:]]})
    stats_path.write_text(json.dumps(stats, indent=1) + "\n", encoding="utf-8")
    return stats


# ----------------------------------------------------------------------------------------------------------------
# Requests derived from a folder (ruling 5)
# ----------------------------------------------------------------------------------------------------------------

WORD = re.compile(r"[a-z0-9]+")


def readable_files(folder: Path) -> list:
    """Relative paths of the files a reader of this tool's rules reads: under the per-file limit, sorted."""
    out = []
    for directory, _dirs, names in os.walk(str(folder)):
        for name in names:
            full = os.path.join(directory, name)
            if os.lstat(full).st_size <= CAP_BYTES:
                out.append(os.path.relpath(full, str(folder)))
    return sorted(out)


def tokens_of(folder: Path, relative: str) -> list:
    with open(os.path.join(str(folder), relative), "rb") as handle:
        return WORD.findall(handle.read().decode("utf-8", "replace").lower())


PER_BAND = {"in-1-file": 5, "in-2-to-0.5pct": 5, "in-0.5-to-10pct": 5, "in-over-10pct": 5, "in-no-file": 2,
            "phrase": 3, "never-together": 3}


def band_of(df: int, total: int) -> str:
    """The band of a word held by `df` of `total` readable files (df >= 1)."""
    if df == 1:
        return "in-1-file"
    if df <= 0.005 * total:
        return "in-2-to-0.5pct"
    if df <= 0.10 * total:
        return "in-0.5-to-10pct"
    return "in-over-10pct"


def document_frequencies(folder: Path, paths=None) -> dict:
    paths = readable_files(folder) if paths is None else paths
    found = {}
    for relative in paths:
        for word in set(tokens_of(folder, relative)):
            found[word] = found.get(word, 0) + 1
    return found


def df_profile(total: int, document_frequency: dict, requests: list) -> dict:
    """Ruling 24: what the folder's words are like, computed: per band the number of words and their smallest and
    largest df, the df of the band's requests, and the widest gap between two consecutive df values (from 2 up)."""
    words = {w: d for w, d in document_frequency.items() if len(w) >= 3}
    counts = {}
    for d in words.values():
        counts[d] = counts.get(d, 0) + 1
    values = sorted(counts)
    gaps = [(values[i + 1] / float(values[i]), values[i], values[i + 1]) for i in range(len(values) - 1)
            if values[i] >= 2]
    bands = {}
    for band in ("in-1-file", "in-2-to-0.5pct", "in-0.5-to-10pct", "in-over-10pct"):
        members = [d for d in words.values() if band_of(d, total) == band]
        asked = [r["df"] for r in requests if r["band"] == band]
        bands[band] = {"words": len(members), "df_min": min(members) if members else None,
                       "df_max": max(members) if members else None, "requests": len(asked),
                       "request_df_min": min(asked) if asked else None, "request_df_max": max(asked) if asked else None}
    widest = max(gaps) if gaps else None
    return {"files": total, "words_of_3_letters_or_more": len(words), "distinct_df_values": len(values),
            "words_per_df": {str(d): counts[d] for d in values},
            "widest_gap": None if widest is None else {"largest_df_below": widest[1], "smallest_df_above": widest[2],
                                                      "words_at_largest_df_below": counts[widest[1]],
                                                      "words_at_smallest_df_above": counts[widest[2]]},
            "bands": bands}


def derive_requests(folder: Path, document_frequency=None) -> list:
    """A fixed list of requests from the folder's own text, grouped by the number of files holding the word (df):
    in 1 file; in 2 files up to 0.5 % of the folder; above 0.5 % up to 10 %; above 10 %; in none; a two-word phrase
    that occurs; two words that never share a file. Up to five words per band, spread evenly over the band's words
    (sorted by df, then alphabetically); a band the folder has no word for has no request (never the nearest word).
    Same folder, same list. Each request: id, band (also `kind`), text, df (the number of files holding the text: for
    a phrase, the files where its two words are adjacent; for "never-together", 0; for an absent word, 0), and for a
    two-word text `df_words`, the df of each word."""
    paths = readable_files(folder)
    total = len(paths)
    if document_frequency is None:
        document_frequency = document_frequencies(folder, paths)
    by_band = {b: [] for b in ("in-1-file", "in-2-to-0.5pct", "in-0.5-to-10pct", "in-over-10pct")}
    for word, df in sorted(document_frequency.items(), key=lambda kv: (kv[1], kv[0])):
        if len(word) >= 3:
            by_band[band_of(df, total)].append(word)
    requests = []
    taken = set()
    for band, words in by_band.items():
        count = min(PER_BAND[band], len(words))
        chosen = [words[(len(words) * (2 * i + 1)) // (2 * count)] for i in range(count)] if count else []
        taken.update(chosen)
        for i, word in enumerate(chosen):
            requests.append({"id": "%s-%d" % (band, i + 1), "band": band, "kind": band, "text": word,
                             "df": document_frequency[word]})
    # the two-word phrase that occurs: adjacent tokens of three files spread over the sorted list
    for i in range(PER_BAND["phrase"]):
        relative = paths[(len(paths) * (2 * i + 1)) // (2 * PER_BAND["phrase"])]
        tokens = tokens_of(folder, relative)
        position = min(len(tokens) - 2, 3 + i)
        while position < len(tokens) - 2 and (len(tokens[position]) < 3 or len(tokens[position + 1]) < 3):
            position += 1  # two adjacent tokens of three letters or more
        pair = (tokens[position], tokens[position + 1])
        requests.append({"id": "phrase-%d" % (i + 1), "band": "phrase", "kind": "phrase", "text": " ".join(pair),
                         "words": list(pair), "df": phrase_df(folder, paths, pair),
                         "df_words": [document_frequency[w] for w in pair]})
    # two words that never share a file: words in 1 to 3 files, the first pairs with disjoint file sets
    candidates = [w for w, df in sorted(document_frequency.items(), key=lambda kv: (kv[1], kv[0]))
                  if 1 <= df <= 3 and len(w) >= 3 and w not in taken][:80]
    holders = word_files(folder, paths, set(candidates))
    pairs = []
    for a in range(len(candidates)):
        for b in range(a + 1, len(candidates)):
            if holders[candidates[a]].isdisjoint(holders[candidates[b]]):
                pairs.append((candidates[a], candidates[b]))
                break
        if len(pairs) == PER_BAND["never-together"]:
            break
    if len(pairs) < PER_BAND["never-together"]:
        raise SystemExit("could not find %d word pairs with no common file" % PER_BAND["never-together"])
    for i, (a, b) in enumerate(pairs):
        requests.append({"id": "never-together-%d" % (i + 1), "band": "never-together", "kind": "never-together",
                         "text": "%s %s" % (a, b), "words": [a, b], "df": 0,
                         "df_words": [document_frequency[a], document_frequency[b]]})
    for i in range(PER_BAND["in-no-file"]):
        word = "qzxjv%dkw" % (i + 1)
        if word in document_frequency:
            raise SystemExit("the absent word %s is in the folder" % word)
        requests.append({"id": "in-no-file-%d" % (i + 1), "band": "in-no-file", "kind": "in-no-file", "text": word,
                         "df": 0})
    return requests



def word_files(folder: Path, paths: list, words: set) -> dict:
    holders = {w: set() for w in words}
    for relative in paths:
        for word in set(tokens_of(folder, relative)) & words:
            holders[word].add(relative)
    return holders


def phrase_df(folder: Path, paths: list, pair: tuple) -> int:
    count = 0
    for relative in paths:
        tokens = tokens_of(folder, relative)
        if pair[0] in tokens and any(tokens[i] == pair[0] and tokens[i + 1] == pair[1]
                                     for i in range(len(tokens) - 1)):
            count += 1
    return count


# ----------------------------------------------------------------------------------------------------------------
# Directory listings
# ----------------------------------------------------------------------------------------------------------------

def dir_listing(path: Path) -> dict:
    listing = {}
    for directory, _dirs, names in os.walk(str(path)):
        for name in names:
            full = os.path.join(directory, name)
            st = os.lstat(full)
            listing[os.path.relpath(full, str(path))] = (st.st_size, st.st_mtime_ns)
    return listing


def dir_bytes(listing: dict) -> int:
    return sum(size for size, _ in listing.values())


def changed_bytes(before: dict, after: dict) -> dict:
    """The bytes of the files an operation created or changed (a file whose size or modification time differs), and
    how many; and how many files it removed."""
    touched = [name for name, value in after.items() if before.get(name) != value]
    return {"files": len(touched), "bytes": sum(after[n][0] for n in touched),
            "created": sum(1 for n in touched if n not in before), "removed": sum(1 for n in before if n not in after)}


def generations_in(listing: dict) -> list:
    """The generation numbers the index directory holds files for (`documents-3.hybseg` is generation 3)."""
    found = set()
    for name in listing:
        m = re.search(r"-(\d+)\.[a-z]+$", name)
        if m:
            found.add(int(m.group(1)))
    return sorted(found)


def sections_of(listing: dict) -> dict:
    """The index directory's size by file: each file is one section (documents, lexical, source, state, ...)."""
    out = {}
    for name, (size, _) in sorted(listing.items()):
        key = re.sub(r"-\d+(\.[^.]*)?$", lambda m: m.group(1) or "", name)
        out[key] = out.get(key, 0) + size
    return out


# ----------------------------------------------------------------------------------------------------------------
# Cells
# ----------------------------------------------------------------------------------------------------------------

ENGINE_PREFIXES = tuple(e + "/" for e in ENGINES[1:])


def cell_file(out_dir: Path, cell_id: str) -> Path:
    return Path(out_dir) / "cells" / (cell_id.replace("/", "--") + ".json")


def judged_text_questions(quick: bool) -> list:
    data = json.loads((ROOT / "fixtures" / "text-search" / "judgments.json").read_text(encoding="utf-8"))
    requests = [{"id": q["id"], "kind": "judged", "text": q["query"]} for q in data["questions"]]
    return requests[:12] if quick else requests


def judged_local_requests(quick: bool) -> list:
    """The 58 cases' requests in the "nearest today" way, by the scorer's own table (imported, not rewritten)."""
    import local_context_score as scorer
    data = json.loads(scorer.DEFAULT_CASES.read_text(encoding="utf-8"))
    out = []
    for case in data["cases"]:
        out.append({"id": case["id"], "kind": case["request"]["op"], "text": case["request"]["query"],
                    "case": case})
    if quick:
        search = [r for r in out if r["kind"] == "search"][:10]
        scan = [r for r in out if r["kind"] == "scan"][:3]
        return search + scan
    return out


def way_names(folder: str) -> list:
    tools = {"judged-text": ("search_knowledge", "find"), "judged-local": ("search_knowledge", "scan")}
    return ["query", "search"] + ["serve-" + t for t in tools.get(folder, ("search_knowledge", "find", "scan"))]


def kinds_of(folder: str) -> tuple:
    return {"judged-text": ("judged",), "judged-local": ("search", "scan")}.get(folder, BANDS)


def all_cells(quick: bool, runs=None, process_min=None, serve_min=None, engines=("searchd",)) -> list:
    """Every cell the full run holds: dicts with id, group, folder, op/way/kind, runs and planned children.
    The three overrides are for trials only (a trial's cells say how many runs they had). `engines` (S7-T4): the
    default is `searchd` alone, whose cells and ids are those of S7-T3; naming the comparator adds the engine's own
    cells on the two judged folders and the consumer application's shape (`slices/*`), then the comparator's cells,
    each id headed by the comparator's name (`comparison_cells`)."""
    runs = runs or (2 if quick else 5)
    process_min = process_min or (4 if quick else 20)
    serve_min = serve_min or (20 if quick else 200)
    scan_min = min(serve_min, SCAN_SERVE_MIN)
    cells = []
    for folder in FOLDERS:
        cells.append({"id": "build/%s" % folder, "group": "build", "folder": folder, "runs": runs, "children": runs,
                      "note": ""})
    cells.append({"id": "start/process", "group": "start", "folder": "none", "runs": START_RUNS,
                  "children": START_RUNS, "note": "searchd --help: a call that does no work"})
    for folder in UPDATE_FOLDERS:
        for op in UPDATE_OPS:
            if op == "one-large" and folder != "heavy":
                continue
            cells.append({"id": "update/%s/%s" % (folder, op), "group": "update", "folder": folder, "op": op,
                          "runs": runs, "children": runs, "note": ""})
    for group, what in (("apply", "searchd apply, changes handed over as a request file"),
                        ("applyserve", "serve --allow-write, one apply_changes request")):
        for folder in UPDATE_FOLDERS:
            for op in HOST_OPS:
                cells.append({"id": "%s/%s/%s" % (group, folder, op), "group": group, "folder": folder, "op": op,
                              "runs": runs, "children": runs, "note": what})
    cells.append({"id": "keepgen/f10000/one-small", "group": "keepgen", "folder": "f10000", "op": "one-small",
                  "runs": runs, "children": runs, "extra": ["--keep-generations", "1"],
                  "note": "index --update --keep-generations 1"})
    for folder in SHARING_FOLDERS:
        for op in SHARING_OPS:
            cells.append({"id": "sharing/%s/%s" % (folder, op), "group": "sharing", "folder": folder, "op": op,
                          "runs": 1, "children": 1, "note": "how much of the new generation the old one shares"})
    for op in SHARING_POSITION_OPS:
        cells.append({"id": "sharing/f10000/%s" % op, "group": "sharing", "folder": "f10000", "op": op, "runs": 1,
                      "children": 1, "note": "the same, for the file at this place among the sorted paths"})
    cells.append({"id": "growth/f10000/ten-apply", "group": "growth", "folder": "f10000", "runs": GROWTH_UPDATES,
                  "children": GROWTH_UPDATES, "note": "ten one-file updates through searchd apply, one after the other"})
    cells.append({"id": "floor/serve", "group": "floor", "folder": "none", "runs": FLOOR_REQUESTS, "children": 1,
                  "note": "ServeSession against a stand-in server that answers at once"})
    for folder in FOLDERS:
        for way in way_names(folder):
            for kind in kinds_of(folder):
                if folder == "judged-local" and way.startswith("serve-") and way[len("serve-"):].replace(
                        "search_knowledge", "search") != kind:
                    continue  # the case's own op picks the tool
                note = ""
                cap = None
                if way.startswith("serve-"):
                    tool = way[len("serve-"):]
                    cells.append({"id": "answer/%s/%s/%s" % (folder, way, kind), "group": "answer", "folder": folder,
                                  "way": way, "kind": kind, "children": 1, "note": note,
                                  "min_requests": scan_min if tool == "scan" else serve_min})
                    continue
                if folder == "f100000" and way == "search" and not quick:
                    cap, note = NO_INDEX_CAP, "capped at %d requests" % NO_INDEX_CAP
                cells.append({"id": "answer/%s/%s/%s" % (folder, way, kind), "group": "answer", "folder": folder,
                              "way": way, "kind": kind, "min_requests": process_min, "children": None,
                              "cap_requests": cap, "note": note})
    if not quick:
        for folder, case in SAMPLE_CASES:
            cells.append({"id": "sample/%s/%s" % (folder, case), "group": "sample", "folder": folder, "case": case,
                          "runs": 3, "children": None, "note": "3 samples of 3 s on a ReleaseSafe build"})
    compared = [e for e in engines if e != "searchd"]
    if compared:
        cells += comparison_cells(cells, quick, runs, process_min, serve_min, compared)
    return cells


def comparison_cells(cells: list, quick: bool, runs, process_min, serve_min, compared: list) -> list:
    """S7-T4 rulings 22 and 24: the engine's update cells on the judged folders, the slices cells, and the comparator's
    cells (a comparator has no counterpart of the engine's no-index `search`, `scan`, `find`, keep-generations, sharing,
    growth, floor and sampling cells; `NO_COUNTERPART` lists them)."""
    runs = runs or (2 if quick else 5)
    out = []
    for group, ops, what in (("update", COMPARED_UPDATE_OPS, ""), ("apply", HOST_OPS, "searchd apply, changes handed over as a request file"),
                             ("applyserve", HOST_OPS, "serve --allow-write, one apply_changes request")):
        for folder in COMPARED_UPDATE_FOLDERS:
            for op in ops:
                out.append({"id": "%s/%s/%s" % (group, folder, op), "group": group, "folder": folder, "op": op,
                            "runs": runs, "children": runs, "note": what})
    if "fts5" in compared:  # ruling 27: the engine's session write, taken on a session that has answered one request
        for folder in UPDATE_FOLDERS + COMPARED_UPDATE_FOLDERS:
            for op in HOST_OPS:
                out.append({"id": "applyserve-open/%s/%s" % (folder, op), "group": "applyserve", "folder": folder,
                            "op": op, "runs": runs, "children": runs, "first_request": True,
                            "note": "serve --allow-write after one unmeasured search, one apply_changes request"})
    shape = SLICE_SHAPE["quick" if quick else "full"]
    for label, mode, keep in SLICE_MODES:
        if label == "fts5" and "fts5" not in compared:
            continue
        out.append({"id": "slices/%s" % label, "group": "slices", "folder": "none", "mode": mode,
                    "runs": shape["runs"], "children": shape["runs"], "slices": shape["slices"], "files": shape["files"],
                    "note": "%d slices of %d new files (1 to 3 KB) onto an index that starts empty%s" % (
                        shape["slices"], shape["files"],
                        "; keep_generations %d" % keep if keep else "" if mode == "fts5" else "; every generation kept (the library's default)"),
                    **({"keep_generations": keep} if keep else {}),
                    **({"engine": "fts5"} if label == "fts5" else {})})
    pool = cells + out
    for engine in compared:
        for c in pool:
            if c["group"] in ("sample", "sharing", "growth", "floor", "keepgen", "slices", "sharing") or c.get("first_request"):
                continue
            if c["group"] == "answer" and (c["way"] not in ("query", "serve-search_knowledge") or c["kind"] == "scan"):
                continue
            if engine == "fts5-nosync" and not (c["folder"] in JUDGED_FOLDERS and (
                    c["group"] == "build" or c.get("op") == "one-small")):
                continue
            if engine == "fts5-tamil" and not (c["folder"] == "judged-local" and c["group"] in ("build", "answer")):
                continue
            if c["group"] in ("update", "apply", "applyserve") and c["op"] == "one-large" and c["folder"] != "heavy":
                continue
            copy = dict(c, id="%s/%s" % (engine, c["id"]), engine=engine)
            if c["group"] == "start":
                if engine != "fts5":
                    continue
                copy["note"] = "fts5_comparator.py start: a process that does nothing"
            if c["group"] == "answer" and c["folder"] == "judged-local":
                copy["note"] = TAMIL_NOTES[engine]
            if c["group"] in ("apply", "applyserve"):
                copy["note"] = "fts5_comparator.py update --changes (a new process)" if c["group"] == "apply" else "serve --allow-write, one apply_changes request"
            if c["group"] == "update":
                copy["note"] = "fts5_comparator.py update --folder"
            out.append(copy)
    if "fts5" in compared:  # S7-T4 ruling 39: what the start cell does not hold, the splitter's import
        out.append({"id": "fts5/start/splitter", "group": "start", "folder": "none", "runs": START_RUNS, "children": START_RUNS,
                    "engine": "fts5", "splitter": True,
                    "note": "fts5_comparator.py start --splitter: the start cell, with the splitter (`search_platform.core`) imported"})
    return out


NO_COUNTERPART = (
    "the engine's no-index `search` way (`answer/*/search/*`): a comparator has no index-less path",
    "the engine's `scan` way and tool (`answer/*/serve-scan/*`, the `scan` cases of the judged-local folder): FTS5 has no counterpart",
    "the engine's `find` tool (`answer/*/serve-find/*`)",
    "`keepgen/*` (`--keep-generations`): one database file keeps no generations",
    "`sharing/*` (what a new generation shares with the old): there is no generation",
    "`growth/*` (ten updates through `searchd apply`, generations accumulating): not run for the comparator",
    "`floor/serve`: the harness's own floor for a session; the comparator's session is read by the same client",
    "`sample/*`: macOS `sample` on a ReleaseSafe `searchd` build",
)


def select_engines(cells: list, engines) -> list:
    """The cells of the engines named (`searchd`'s cells carry no `engine` key)."""
    return [c for c in cells if c.get("engine", "searchd") in engines]


def select_cells(cells: list, patterns: str) -> list:
    if not patterns:
        return cells
    pats = [p for p in patterns.split(",") if p]
    return [c for c in cells if any(fnmatch.fnmatchcase(c["id"], p) for p in pats)]


def read_tree(path) -> int:
    """Plain reads of a file or of every file under a directory, nothing measured: puts the files in the file cache
    (nothing here empties it, and nothing can be promised about what the system keeps)."""
    target = Path(path)
    files = [target] if target.is_file() else [Path(d) / n for d, _x, names in os.walk(str(target)) for n in names]
    total = 0
    for item in files:
        try:
            with open(str(item), "rb") as handle:
                while True:
                    block = handle.read(1 << 20)
                    if not block:
                        break
                    total += len(block)
        except OSError:
            pass
    return total


def warm_status(read_median, reference_bytes, reference: str) -> dict:
    """Ruling 22: whether a cell was warm. `read_median` is the median over its runs of the bytes the child read from
    storage (macOS counter; None where it is not measured). Not warm when it exceeds WARM_SHARE of the reference size
    (the index directory, or the source folder for a build or a no-index request) and WARM_FLOOR bytes."""
    if read_median is None:
        return {"warm": None, "reason": "not measured: no storage counter on this platform or for this kind of cell"}
    limit = max(WARM_SHARE * reference_bytes, WARM_FLOOR)
    return {"warm": bool(read_median <= limit), "storage_read_median_bytes": read_median, "reference": reference,
            "reference_bytes": reference_bytes, "limit_bytes": int(limit),
            "share_of_reference": round(read_median / reference_bytes, 4) if reference_bytes else None}


def common_affixes(old: Path, new: Path) -> dict:
    """How much of the new file the old one shares by a common prefix and a common suffix (bytes)."""
    size_old, size_new = os.path.getsize(str(old)), os.path.getsize(str(new))
    limit = min(size_old, size_new)
    block = 1 << 20
    prefix = 0
    with open(str(old), "rb") as a, open(str(new), "rb") as b:
        while prefix < limit:
            x, y = a.read(min(block, limit - prefix)), b.read(min(block, limit - prefix))
            if x == y:
                prefix += len(x)
                continue
            i = 0
            while x[i] == y[i]:
                i += 1
            prefix += i
            break
        suffix = 0
        room = limit - prefix
        while suffix < room:
            step = min(block, room - suffix)
            a.seek(size_old - suffix - step)
            b.seek(size_new - suffix - step)
            x, y = a.read(step), b.read(step)
            if x == y:
                suffix += step
                continue
            i = 1
            while x[-i] == y[-i]:
                i += 1
            suffix += i - 1
            break
    return {"size_old": size_old, "size_new": size_new, "common_prefix": prefix, "common_suffix": suffix,
            "shared_bytes": prefix + suffix, "identical": size_old == size_new and prefix == size_old}


def cell_summary(cell: dict) -> dict:
    """A cell without its per-run and per-request arrays (the summary the committed evidence keeps)."""
    return {k: v for k, v in cell.items() if k not in ("runs", "request_us_all")}


def label_for(load_before: float, load_after: float, limit: float, quick: bool,
              loaded_limit: float = LOADED_LIMIT) -> str:
    """`quick` for a quick run; else `baseline` if the 1-minute load average is below `limit` at the cell's start and
    at its end, `loaded` if it is below `loaded_limit` at both ends (ruling 21), otherwise `trial`."""
    if quick:
        return "quick"
    worst = max(load_before, load_after)
    if worst < limit:
        return "baseline"
    return "loaded" if worst < loaded_limit else "trial"


def process_label(path: str) -> str:
    """Ruling 31: a process is named only if its executable lies under a system directory (SYSTEM_PREFIXES); the name
    is then the last path component. Anything else (an application, a tool) is recorded as `other`."""
    path = path.strip()
    if path.startswith(SYSTEM_PREFIXES):
        return path.rsplit("/", 1)[-1]
    return "other"


def busiest_processes(count: int = 2) -> list:
    """The names and CPU shares of the busiest processes (`ps`), excluding this process and its children. A name is
    kept only for a system process (process_label) and cut to its last path component; every other process is
    recorded as `other` with its CPU share, so no application, home path or user name can be kept."""
    try:
        done = subprocess.run(["ps", "-Ao", "pid=,ppid=,pcpu=,comm="], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return []
    rows = []
    for line in done.stdout.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        try:
            pid, ppid, cpu = int(parts[0]), int(parts[1]), float(parts[2])
        except ValueError:
            continue
        last = parts[3].strip().rsplit("/", 1)[-1]
        if pid in (os.getpid(), os.getppid()) or ppid == os.getpid() or last in ("ps", "python3", "Python"):
            continue
        rows.append((cpu, process_label(parts[3])))
    rows.sort(key=lambda r: -r[0])
    return [{"name": name, "cpu_percent": cpu} for cpu, name in rows[:count]]


def label_header(rows: list) -> str:
    """One line over a table: how many of its cells carry each label, and the range of load they saw."""
    counts = {}
    loads = []
    for c in rows:
        counts[c["label"]] = counts.get(c["label"], 0) + 1
        loads += [c["load_average_before"][0], c["load_average_after"][0]]
    text = ", ".join("%d %s" % (n, k) for k, n in sorted(counts.items()))
    if loads:
        text += "; 1-minute load from %.2f to %.2f at the cells' starts and ends" % (min(loads), max(loads))
    return "Cells in this table: %s." % text


class SearchdAdapter:
    """The engine adapter (S7-T4, ruling 2): every operation a cell needs from an engine, in one place. `searchd` is
    the first implementation; its command lines and JSON-RPC methods are written here and nowhere else in the
    harness. An adapter has `name`, `binary` and these operations (a second engine implements the same):

    - `build(folder, index, tmp_dir)`                      build an index of a folder in a new process (keeps stdout)
    - `update_from_folder(folder, index, tmp_dir, extra)`  bring an index up to date by rescanning the folder
    - `apply_changes(index, request_file, tmp_dir)`        update an index from a change list in a file, new process
    - `apply_changes_in_session(index, request, limit_s)`  the same through a held-open session, one request
    - `process_argv(...)` and `run_request(...)`           answer one request in a new process
    - `open_session(index, limit_s, extra_args)`           a held-open session: `ServeSession`
    - `session_call(folder_name, tool, request)`           the (method, params) a session is sent for a request
    - `start_cost(tmp_dir)`                                a process that starts and does nothing
    - `index_listing(index)` and `index_bytes(listing)`    the index's files (name -> size, mtime) and their bytes
    Each process operation returns `run_child`'s result (wall_ms, CPU, peak memory, storage counters, returncode,
    timed_out, stdout_bytes); those that keep stdout carry the engine's own report as `engine_report`."""

    name = "searchd"

    def __init__(self, binary: Path):
        self.binary = Path(binary).resolve()

    def build(self, folder: Path, index: Path, tmp_dir) -> dict:
        r = run_child([self.binary, "index", folder, "--out", index], TIME_LIMITS["build"], keep_stdout=True,
                      tmp_dir=tmp_dir)
        r["engine_report"] = key_values(r.pop("stdout", ""))
        r.pop("stderr", None)
        return r

    def update_from_folder(self, folder: Path, index: Path, tmp_dir, extra=()) -> dict:
        r = run_child([self.binary, "index", folder, "--out", index, "--update", *extra], TIME_LIMITS["update"],
                      keep_stdout=True, tmp_dir=tmp_dir)
        r["engine_report"] = counts_only(r.pop("stdout", ""))
        r.pop("stderr", None)
        return r

    def apply_changes(self, index: Path, request_file: Path, tmp_dir, report: bool = True) -> dict:
        r = run_child([self.binary, "apply", index, "--changes", request_file, "--json"], TIME_LIMITS["update"],
                      keep_stdout=report, tmp_dir=tmp_dir)
        if report:
            r["engine_report"] = counts_only(r.pop("stdout", ""))
            r.pop("stderr", None)
        return r

    def apply_changes_in_session(self, index: Path, request: dict, first_request: bool = False) -> dict:
        """One `searchd serve --allow-write` on the index, one `apply_changes` request timed at the client. With
        `first_request` (S7-T4 ruling 27: the comparison's shape) the session answers one unmeasured search first, so
        that the change is timed on a session that is open and has answered a request, as the comparator's is."""
        session = self.open_session(index, TIME_LIMITS["update"], extra_args=("--allow-write",))
        failed = False
        report = {}
        elapsed = first = 0.0
        try:
            if first_request:
                first, _ = session.call("search_knowledge", {"query": "warm", "top_k": 1})
            elapsed, response = session.call("apply_changes", request)
            document = json.loads(response) if response else {}
            if "result" in document:
                report = {k: v for k, v in document["result"].items() if isinstance(v, int) and not isinstance(v, bool)}
            else:
                failed = True
        finally:
            usage = session.close()
        usage["process_wall_ms"] = usage["wall_ms"]
        usage["wall_ms"] = elapsed / 1000.0
        if first_request:
            usage["unmeasured_first_request_ms"] = first / 1000.0
        usage["engine_report"] = report
        if failed:
            usage["returncode"] = usage["returncode"] or 1
        return usage

    def process_argv(self, name: str, way: str, request: dict, index: Path, folder: Path, tmp_dir) -> list:
        text = request["text"]
        if name == "judged-local":
            import local_context_score as scorer
            case = request["case"]
            plan = scorer.plan_request("direct", case["request"], "nearest")
            if way == "search":
                ctx = {"folder": folder, "top_k": SERVE_TOP_K, "field": None, "scratch": tmp_dir}
                return [self.binary] + scorer.direct_args(case, plan, ctx)
            if request["kind"] == "scan":
                argv = [self.binary, "scan", index, text, "--json", "--page-size", "100", "--time-ms", "30000"]
                if plan["prefix"]:
                    argv += ["--path-prefix", plan["prefix"]]
                return argv
            return [self.binary, "query", index, text]
        if way == "query":
            return [self.binary, "query", index, text]
        return [self.binary, "search", folder, text]

    def run_request(self, name: str, way: str, request: dict, index: Path, folder: Path, tmp_dir) -> dict:
        return run_child(self.process_argv(name, way, request, index, folder, tmp_dir), TIME_LIMITS["request"],
                         tmp_dir=tmp_dir)

    def open_session(self, index: Path, limit_s: float, extra_args=()) -> "ServeSession":
        return ServeSession(self.binary, index, limit_s, extra_args)

    def session_call(self, name: str, tool: str, request: dict):
        text = request["text"]
        if name == "judged-local":
            import local_context_score as scorer
            case = request["case"]
            plan = scorer.plan_request("walk", case["request"], "nearest")
            return scorer.tool_call(case, plan, "", {"top_k": SERVE_TOP_K, "field": None})
        if tool == "search_knowledge":
            return "search_knowledge", {"query": text, "top_k": SERVE_TOP_K}
        if tool == "find":
            return "find", {"query": text, "mode": "phrase" if request["kind"] == "phrase" else "words",
                            "page_size": 20}
        return "scan", {"pattern": text}

    def start_cost(self, tmp_dir) -> dict:
        return run_child([self.binary, "--help"], TIME_LIMITS["request"], tmp_dir=tmp_dir)

    @staticmethod
    def index_listing(index: Path) -> dict:
        return dir_listing(index)

    @staticmethod
    def index_bytes(listing: dict) -> int:
        return dir_bytes(listing)

    @staticmethod
    def ready(index: Path) -> bool:
        return (index / "MANIFEST").exists()


def numbers_only(text: str) -> dict:
    """The numbers of a JSON object printed by the comparator (counts and its two clocks)."""
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return {k: v for k, v in data.items() if isinstance(v, (int, float)) and not isinstance(v, bool)} \
        if isinstance(data, dict) else {}


class Fts5Adapter:
    """The comparator (S7-T4 ruling 22): the same operations as `SearchdAdapter`, each a child of `fts5_comparator.py`.
    `name` is `fts5` (the measured configuration), `fts5-nosync` (synchronous OFF) or `fts5-tamil` (the Tamil marks as
    token characters); the last two are labelled variants on the judged folders only."""

    SCRIPT = SCRIPTS / "fts5_comparator.py"
    FLAGS = {"fts5": (), "fts5-nosync": ("--sync", "off"), "fts5-tamil": ("--tokenizer", "tamil-marks")}

    def __init__(self, name: str = "fts5", python=None):
        self.name = name
        self.python = Path(python or sys.executable)
        self.binary = self.python

    def command(self, *args) -> list:
        return [self.python, "-I", self.SCRIPT, *args]

    def build(self, folder: Path, index: Path, tmp_dir) -> dict:
        r = run_child(self.command("build", folder, index, *self.FLAGS[self.name]), TIME_LIMITS["build"],
                      keep_stdout=True, tmp_dir=tmp_dir)
        r["engine_report"] = numbers_only(r.pop("stdout", ""))
        r.pop("stderr", None)
        return r

    def update_from_folder(self, folder: Path, index: Path, tmp_dir, extra=()) -> dict:
        r = run_child(self.command("update", index, "--folder", folder), TIME_LIMITS["update"], keep_stdout=True,
                      tmp_dir=tmp_dir)
        r["engine_report"] = numbers_only(r.pop("stdout", ""))
        r.pop("stderr", None)
        return r

    def apply_changes(self, index: Path, request_file: Path, tmp_dir, report: bool = True) -> dict:
        r = run_child(self.command("update", index, "--changes", request_file), TIME_LIMITS["update"],
                      keep_stdout=report, tmp_dir=tmp_dir)
        if report:
            r["engine_report"] = numbers_only(r.pop("stdout", ""))
            r.pop("stderr", None)
        return r

    def apply_changes_in_session(self, index: Path, request: dict) -> dict:
        """One `serve --allow-write` on the index, one `apply_changes` request timed at the client. The interpreter takes
        about 150 ms to start and load what a write needs, which is not a request's time in a held-open session (ruling 6):
        the session answers one unmeasured search first (its time is in the run as `unmeasured_first_request_ms`). The
        engine's cell of S7-T3 has no such request (its process starts in about 2 ms: `start/process`)."""
        session = self.open_session(index, TIME_LIMITS["update"], extra_args=("--allow-write",))
        failed = False
        report = {}
        elapsed = first = 0.0
        try:
            first, _ = session.call("search_knowledge", {"query": "warm", "top_k": 1})
            elapsed, response = session.call("apply_changes", request)
            document = json.loads(response) if response else {}
            if "result" in document:
                report = numbers_only(json.dumps(document["result"]))
            else:
                failed = True
        finally:
            usage = session.close()
        usage["process_wall_ms"] = usage["wall_ms"]
        usage["wall_ms"] = elapsed / 1000.0
        usage["unmeasured_first_request_ms"] = first / 1000.0
        usage["engine_report"] = report
        if failed:
            usage["returncode"] = usage["returncode"] or 1
        return usage

    index_listing = staticmethod(SearchdAdapter.index_listing)
    index_bytes = staticmethod(SearchdAdapter.index_bytes)

    @staticmethod
    def ready(index: Path) -> bool:
        """The database is there and its build finished (the row a build writes last; S7-T4 ruling 42)."""
        sys.path.insert(0, str(SCRIPTS))
        try:
            import fts5_comparator
        finally:
            sys.path.remove(str(SCRIPTS))
        return fts5_comparator.is_complete(index)

    def process_argv(self, name: str, way: str, request: dict, index: Path, folder: Path, tmp_dir) -> list:
        return self.command("query", index, request["text"])

    def run_request(self, name: str, way: str, request: dict, index: Path, folder: Path, tmp_dir) -> dict:
        return run_child(self.process_argv(name, way, request, index, folder, tmp_dir), TIME_LIMITS["request"],
                         tmp_dir=tmp_dir)

    def open_session(self, index: Path, limit_s: float, extra_args=()) -> "ServeSession":
        return ServeSession(self.python, index, limit_s, extra_args,
                            command=self.command("serve", index, *extra_args))

    def session_call(self, name: str, tool: str, request: dict):
        return "search_knowledge", {"query": request["text"], "top_k": SERVE_TOP_K}

    def start_cost(self, tmp_dir, splitter: bool = False) -> dict:
        return run_child(self.command("start", *(("--splitter",) if splitter else ())), TIME_LIMITS["request"], tmp_dir=tmp_dir)

    def check_argv(self, index: Path, engine_index: Path, searchd: Path) -> list:
        return self.command("check", index, "--engine-index", engine_index, "--searchd", searchd,
                            "--reader-limit-bytes", READER_LIMIT_BYTES)


class Runner:
    def __init__(self, searchd: Path, ws: Workspace, out_dir: Path, force: bool = False, rerun_trials: bool = False,
                 sample_searchd=None, load_limit: float = LOAD_LIMIT, rerun_loaded: bool = False,
                 engines=("searchd",), library=None):
        self.rerun_loaded = rerun_loaded
        self.searchd = Path(searchd).resolve()
        self.engine = SearchdAdapter(self.searchd)
        self.adapters = {"searchd": self.engine}
        for engine_name in engines:
            if engine_name != "searchd":
                self.adapters[engine_name] = Fts5Adapter(engine_name)
        self.library = Path(library).resolve() if library else LIBRARY_DEFAULT
        self.ws = ws
        self.out = Path(out_dir)
        self.force = force
        self.rerun_trials = rerun_trials
        self.sample_searchd = None if sample_searchd is None else Path(sample_searchd).resolve()
        self.sample_engine = None if self.sample_searchd is None else SearchdAdapter(self.sample_searchd)
        self.load_limit = load_limit
        self.requests_cache = {}
        self.stats = {}

    # ---- folders and indexes
    def folder_stats(self, name: str) -> dict:
        if name not in self.stats:
            self.stats[name] = make_folder(self.ws, name)
        return self.stats[name]

    def index_path(self, name: str) -> Path:
        return self.ws.index(name, self.engine.name)

    def ensure_index(self, name: str) -> Path:
        self.folder_stats(name)
        index = self.index_path(name)
        if not self.engine.ready(index):
            self.ws.remove(index)
            done = self.engine.build(self.ws.folder(name), index, self.ws.tmp)
            if done["returncode"] != 0 or done["timed_out"]:
                raise SystemExit("index build failed for %s (exit %s)" % (name, done["returncode"]))
            if self.engine.name != "searchd":
                check = self.passage_check(name, index)
                if not check.get("equal"):
                    raise SystemExit("the comparator's passages of %s differ from the engine's: %s" % (name, check))
        return index

    def searchd_index(self, name: str) -> Path:
        """The engine's own index of a folder (the reference of the passage check), made if it is not there."""
        keep = self.engine
        self.engine = self.adapters["searchd"]
        try:
            return self.ensure_index(name)
        finally:
            self.engine = keep

    def passage_check(self, name: str, index: Path) -> dict:
        """Ruling 15: every passage of the comparator's index against the engine's index of the same folder, in a child of
        its own (outside any timed part); its wall time and peak memory are recorded with the result."""
        engine_index = self.searchd_index(name)
        r = run_child(self.engine.check_argv(index, engine_index, self.adapters["searchd"].binary),
                      TIME_LIMITS["check"], keep_stdout=True, tmp_dir=self.ws.tmp)
        try:
            report = json.loads(r.get("stdout", "").strip().splitlines()[-1])
        except (ValueError, IndexError):
            report = {"equal": False, "error": "the check printed no result: " + r.get("stderr", "")[-200:]}
        if r["returncode"] != 0 or r["timed_out"]:
            report["equal"] = False
        report.update({"check_wall_ms": r["wall_ms"], "check_peak_rss_bytes": r["maxrss_bytes"],
                       "check_returncode": r["returncode"], "check_timed_out": r["timed_out"],
                       "check_passed_2gb": r["maxrss_bytes"] > PASSAGE_CHECK_LIMIT})
        return report

    def clock_fields(self, runs: list) -> dict:
        """The comparator's two clocks (ruling 16), for a build or an update cell; nothing for the engine."""
        if self.engine.name == "searchd":
            return {}
        return {"comparator_clocks_ms": {k: summarize(r["engine_report"][k] for r in runs if k in r.get("engine_report", {}))
                                         for k in ("python_cut_ms", "sqlite_ms", "inside_ms")}}

    def requests(self, name: str) -> list:
        if name not in self.requests_cache:
            self.folder_stats(name)
            if name == "judged-text":
                self.requests_cache[name] = judged_text_questions(self.ws.quick)
            elif name == "judged-local":
                self.requests_cache[name] = judged_local_requests(self.ws.quick)
            else:
                path = self.out / "requests" / (name + ".json")
                if path.exists():
                    self.requests_cache[name] = json.loads(path.read_text(encoding="utf-8"))
                else:
                    frequencies = document_frequencies(self.ws.folder(name))
                    derived = derive_requests(self.ws.folder(name), frequencies)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    profile = df_profile(len(readable_files(self.ws.folder(name))), frequencies, derived)
                    path.with_suffix(".df-profile.json").write_text(json.dumps(profile, indent=1) + "\n",
                                                                   encoding="utf-8")
                    path.write_text(json.dumps(derived, indent=1) + "\n", encoding="utf-8")
                    self.requests_cache[name] = derived
        return self.requests_cache[name]

    # ---- one cell
    def run_cell(self, cell: dict) -> bool:
        path = cell_file(self.out, cell["id"])
        if path.exists() and not self.force:
            old = json.loads(path.read_text(encoding="utf-8")).get("label")
            if not ((self.rerun_trials and old == "trial") or (self.rerun_loaded and old in ("loaded", "trial"))):
                print("skip   %s (done)" % cell["id"], flush=True)
                return False
        if cell["group"] == "sample" and (self.sample_searchd is None or sys.platform != "darwin"):
            print("skip   %s (needs --sample-searchd and macOS)" % cell["id"], flush=True)
            return False
        busiest = busiest_processes()
        load_before = os.getloadavg()
        started = time.time()
        wall = time.perf_counter()
        self.engine = self.adapters.get(cell.get("engine", "searchd"), self.adapters["searchd"])
        if cell["group"] == "slices":
            record = self.slices_cell(cell)
        elif cell["group"] == "build":
            record = self.build_cell(cell)
        elif cell["group"] in ("update", "apply", "applyserve", "keepgen"):
            record = self.update_cell(cell)
        elif cell["group"] == "start":
            record = self.start_cell(cell)
        elif cell["group"] == "sharing":
            record = self.sharing_cell(cell)
        elif cell["group"] == "growth":
            record = self.growth_cell(cell)
        elif cell["group"] == "floor":
            record = self.floor_cell(cell)
        elif cell["group"] == "sample":
            record = self.sample_cell(cell)
        else:
            record = self.answer_cell(cell)
        record["warm"] = self.warm_of(cell, record)
        load_after = os.getloadavg()
        label = label_for(load_before[0], load_after[0], self.load_limit, self.ws.quick)
        if cell.get("engine", "searchd") != "searchd":
            record["engine"] = cell["engine"]
        record.update({"schema": SCHEMA, "id": cell["id"], "group": cell["group"], "folder": cell["folder"],
                       "label": label, "busiest_processes_at_start": busiest,
                       "load_average_before": [round(x, 2) for x in load_before],
                       "load_average_after": [round(x, 2) for x in load_after],
                       "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
                       "cell_seconds": round(time.perf_counter() - wall, 2)})
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        os.replace(str(temporary), str(path))
        print("done   %s  n=%s  %.1f s  load %s -> %s  %s" % (
            cell["id"], record.get("n"), record["cell_seconds"], record["load_average_before"][0],
            record["load_average_after"][0], label), flush=True)
        return True

    def warm_of(self, cell: dict, record: dict) -> dict:
        """Ruling 22: warm or not warm, from the runs' median storage read against the index directory (update, apply,
        keep-generations, `query`) or the source folder (build, no-index `search`)."""
        group = cell["group"]
        none = {"warm": None, "reason": "not applicable: no per-run storage counter for this kind of cell"}
        if record.get("empty") or group in ("start", "sharing", "sample", "growth", "floor", "slices") or "disk_read_bytes" not in record:
            return none
        median = record["disk_read_bytes"]["p50"]
        if group == "build":
            return warm_status(median, record["folder_stats"]["bytes"], "source folder")
        if group in ("update", "apply", "applyserve", "keepgen"):
            return warm_status(median, record["index_bytes_before"]["p50"], "index directory")
        if cell.get("way") == "query":
            return warm_status(median, self.engine.index_bytes(self.engine.index_listing(self.index_path(cell["folder"]))), "index directory")
        return warm_status(median, self.folder_stats(cell["folder"])["bytes"], "source folder")

    @staticmethod
    def per_run(runs: list) -> dict:
        out = {"wall_ms": summarize(r["wall_ms"] for r in runs),
               "user_cpu_ms": summarize(r["user_ms"] for r in runs),
               "sys_cpu_ms": summarize(r["sys_ms"] for r in runs),
               "peak_rss_bytes": summarize(r["maxrss_bytes"] for r in runs),
               "ru_inblock_oublock_max": [max(r["inblock"] for r in runs), max(r["oublock"] for r in runs)]}
        if all("disk_read_bytes" in r for r in runs):
            out["disk_read_bytes"] = summarize(r["disk_read_bytes"] for r in runs)
            out["disk_written_bytes"] = summarize(r["disk_written_bytes"] for r in runs)
            out["logical_written_bytes"] = summarize(r["logical_written_bytes"] for r in runs)
        else:
            out["disk_counters"] = NOT_MEASURED_DISK
        return out

    # ---- build
    def build_cell(self, cell: dict) -> dict:
        name = cell["folder"]
        stats = self.folder_stats(name)
        folder, index = self.ws.folder(name), self.index_path(name)
        planned = cell["runs"]
        runs = []
        reduced = False
        read_tree(folder)  # ruling 22: the source folder is read once, unmeasured, before the timed runs
        for i in range(planned):
            self.ws.remove(index)
            r = self.engine.build(folder, index, self.ws.tmp)
            listing = self.engine.index_listing(index)
            r["index_bytes"] = self.engine.index_bytes(listing)
            runs.append(r)
            if r["returncode"] != 0 or r["timed_out"]:
                break
            if name == "f100000" and not self.ws.quick and i == 0 and r["wall_ms"] > 300_000:
                reduced = True
                planned = 3
            if i + 1 >= planned:
                break
        out = {"n": len(runs), "planned_runs": cell["runs"], "reduced_to_three": reduced,
               "folder_stats": {k: stats[k] for k in ("files", "bytes", "largest_file_bytes")},
               "errors": sum(1 for r in runs if r["returncode"] != 0 or r["timed_out"]),
               "timed_out": sum(1 for r in runs if r["timed_out"]),
               "index_bytes": summarize(r["index_bytes"] for r in runs),
               "bytes_written_to_index_dir": summarize(r["index_bytes"] for r in runs),
               "engine_report": runs[-1]["engine_report"], "runs": runs}
        out.update(self.per_run(runs))
        out.update(self.clock_fields(runs))
        listing = self.engine.index_listing(index)
        out["index_sections_bytes"] = sections_of(listing)
        out["index_size_budget"] = self.size_budget(index)
        if self.engine.name != "searchd" and not out["errors"]:
            out["passages_check"] = self.passage_check(name, index)  # ruling 15: not in any timed run
            if not out["passages_check"].get("equal"):
                out["errors"] += 1  # a build whose passages differ is an error, not a measurement
        return out

    def size_budget(self, index: Path) -> dict:
        if self.engine.name != "searchd":  # the budget script reads the engine's format: here, the files of the directory
            return {"available": True, "files": [{"file": n, "bytes": size} for n, (size, _) in
                                                 sorted(self.engine.index_listing(index).items())]}
        target = self.ws.tmp / "budget.json"
        done = run_plain([sys.executable, "-I", SCRIPTS / "index_size_budget.py", "budget", index, "--out", target])
        if done.returncode != 0:
            return {"available": False, "reason": (done.stderr.strip().splitlines() or ["failed"])[0][:200]}
        data = json.loads(target.read_text(encoding="utf-8"))
        return {"available": True, "files": data.get("files", data)}

    # ---- update (index --update), apply (a request file), apply over serve, and the keep-generations cell
    def update_cell(self, cell: dict) -> dict:
        name, op, group = cell["folder"], cell["op"], cell["group"]
        base = self.ensure_index(name)
        folder = self.ws.folder(name)
        mutation = Mutation(folder, op, self.ws.quick)
        copy = self.ws.work / ("update-" + name)
        request_file = self.ws.work / "apply-request.json"
        runs = []
        read_tree(folder)  # ruling 22: the folder, then (each run) the cloned index and the changed files, unmeasured
        for _ in range(cell["runs"]):
            self.ws.remove(copy)
            clone_directory(base, copy)
            before = self.engine.index_listing(copy)
            mutation.apply()
            read_tree(copy)
            for relative in mutation.targets:
                if os.path.exists(mutation.full(relative)):
                    read_tree(mutation.full(relative))
            try:
                if group in ("update", "keepgen"):
                    r = self.engine.update_from_folder(folder, copy, self.ws.tmp, cell.get("extra", []))
                else:
                    request = mutation.request()
                    request_file.write_text(json.dumps(request, separators=(",", ":")), encoding="utf-8")
                    if group == "apply":
                        r = self.engine.apply_changes(copy, request_file, self.ws.tmp)
                    else:
                        r = (self.engine.apply_changes_in_session(copy, request, first_request=True)
                             if cell.get("first_request") else self.engine.apply_changes_in_session(copy, request))
                    r["request_bytes"] = request_file.stat().st_size
                    r["request_changes"] = len(request["changes"])
            finally:
                mutation.revert()
            r.pop("stderr", None)
            after = self.engine.index_listing(copy)
            r["index_bytes_before"] = self.engine.index_bytes(before)
            r["index_bytes_after"] = self.engine.index_bytes(after)
            r["index_dir_written"] = changed_bytes(before, after)
            r["generations_after"] = generations_in(after)
            r["files_removed_from_index_dir"] = sorted(n for n in before if n not in after)
            runs.append(r)
            if r["returncode"] != 0 or r["timed_out"]:
                break
        self.ws.remove(copy)
        if request_file.exists():
            request_file.unlink()
        out = {"n": len(runs), "op": op, "path": group, "what": mutation.description,
               "files_touched": len(mutation.targets),
               "errors": sum(1 for r in runs if r["returncode"] != 0 or r["timed_out"]),
               "timed_out": sum(1 for r in runs if r["timed_out"]),
               "index_bytes_before": summarize(r["index_bytes_before"] for r in runs),
               "index_bytes_after": summarize(r["index_bytes_after"] for r in runs),
               "bytes_written_to_index_dir": summarize(r["index_dir_written"]["bytes"] for r in runs),
               "files_written_to_index_dir": summarize(r["index_dir_written"]["files"] for r in runs),
               "generations_in_directory_before": generations_in(before),
               "generations_in_directory_after": runs[-1]["generations_after"],
               "files_removed_from_index_dir": runs[-1]["files_removed_from_index_dir"],
               "engine_report": runs[-1]["engine_report"], "runs": runs}
        if group in ("apply", "applyserve"):
            out["request_bytes"] = runs[-1].get("request_bytes")
            out["request_changes"] = runs[-1].get("request_changes")
        if group == "applyserve" and runs[0]["returncode"] != 0:
            out["not_measured"] = ("not measured: the `serve` process exited on this request (%s bytes, %s changes) "
                                   "without an answer" % (out["request_bytes"], out["request_changes"]))
        if cell.get("first_request"):
            out["first_request"] = "one unmeasured search_knowledge request before the change (S7-T4 ruling 27)"
        if group == "applyserve":
            out["wall_ms_is"] = "the apply_changes request at the client (the process's own wall is process_wall_ms)"
        if group == "keepgen":
            out["extra_arguments"] = cell.get("extra", [])
        out.update(self.per_run(runs))
        out.update(self.clock_fields(runs))
        return out

    def start_cell(self, cell: dict) -> dict:
        """The cost of starting a process: `searchd --help` (prints and exits), START_RUNS runs; ruling 28."""
        runs = []
        for _ in range(cell["runs"]):
            r = self.engine.start_cost(self.ws.tmp, splitter=True) if cell.get("splitter") else self.engine.start_cost(self.ws.tmp)
            runs.append(r)
        out = {"n": len(runs), "errors": sum(1 for r in runs if r["returncode"] != 0 or r["timed_out"]),
               "timed_out": sum(1 for r in runs if r["timed_out"]), "runs": runs,
               "what": "searchd --help: the process starts, prints its usage and exits" if self.engine.name == "searchd"
               else "fts5_comparator.py start --splitter: the start cell, then the splitter (`search_platform.core`) imported"
               if cell.get("splitter") else "fts5_comparator.py start: the interpreter starts, imports what a request needs, and exits"}
        out.update(self.per_run(runs))
        return out

    def sharing_cell(self, cell: dict) -> dict:
        """Ruling 29: after one `index --update` (one changed file, or nothing changed), how much of each new section
        file the old generation shares by a common prefix and suffix, and which sections are byte-identical."""
        name, op = cell["folder"], cell["op"]
        base = self.ensure_index(name)
        folder = self.ws.folder(name)
        mutation = Mutation(folder, op, self.ws.quick)
        copy = self.ws.work / ("sharing-" + name)
        self.ws.remove(copy)
        clone_directory(base, copy)
        before = self.engine.index_listing(copy)
        mutation.apply()
        try:
            r = self.engine.update_from_folder(folder, copy, self.ws.tmp)
            report = r["engine_report"]
        finally:
            mutation.revert()
        after = self.engine.index_listing(copy)
        old_generation, new_generation = generations_in(before)[-1], generations_in(after)[-1]
        sections = {}
        for name_new in sorted(after):
            m = re.match(r"^(documents|lexical|profile|source|state)-(\d+)(\..*)$", name_new)
            if not m or int(m.group(2)) != new_generation:
                continue
            old_name = "%s-%d%s" % (m.group(1), old_generation, m.group(3))
            if old_name in before:
                sections[m.group(1)] = common_affixes(copy / old_name, copy / name_new)
        new_total = sum(s["size_new"] for s in sections.values())
        shared = sum(s["shared_bytes"] for s in sections.values())
        out = {"n": 1, "op": op, "errors": 1 if r["returncode"] != 0 else 0, "timed_out": 0,
               "old_generation": old_generation, "new_generation": new_generation, "engine_report": report,
               "sections": sections, "new_sections_bytes": new_total, "shared_bytes": shared,
               "shared_share": round(shared / float(new_total), 4) if new_total else None,
               "identical_sections": sorted(k for k, s in sections.items() if s["identical"]),
               "files_written_to_index_dir": changed_bytes(before, after)["files"],
               "bytes_written_to_index_dir": changed_bytes(before, after)["bytes"],
               "old_generation_files_touched": sum(1 for n in before if n in after and before[n] != after[n])}
        self.ws.remove(copy)
        return out

    def growth_cell(self, cell: dict) -> dict:
        """Ruling 33: GROWTH_UPDATES one-file updates through `searchd apply`, each on the result of the last (a clone of
        the starting index): the directory's size, file count and generations after each."""
        import base64
        name = cell["folder"]
        base = self.ensure_index(name)
        folder = self.ws.folder(name)
        mutation = Mutation(folder, "one-small", self.ws.quick)
        relative = mutation.small
        with open(mutation.full(relative), "rb") as handle:
            original = handle.read()
        copy = self.ws.work / ("growth-" + name)
        request_file = self.ws.work / "growth-request.json"
        self.ws.remove(copy)
        clone_directory(base, copy)
        read_tree(copy)
        listing = self.engine.index_listing(copy)
        steps = [{"update": 0, "index_dir_bytes": self.engine.index_bytes(listing), "files": len(listing),
                  "generations": generations_in(listing)}]
        runs, errors = [], 0
        for i in range(1, cell["runs"] + 1):
            content = original + ("\nupdate number %d\n" % i).encode()
            request = {"changes": [{"op": "change", "root_id": "r-legacy", "path": relative,
                                    "content_base64": base64.b64encode(content).decode("ascii")}]}
            request_file.write_text(json.dumps(request, separators=(",", ":")), encoding="utf-8")
            r = self.engine.apply_changes(copy, request_file, self.ws.tmp, report=False)
            runs.append(r)
            if r["returncode"] != 0 or r["timed_out"]:
                errors += 1
                break
            listing = self.engine.index_listing(copy)
            steps.append({"update": i, "index_dir_bytes": self.engine.index_bytes(listing), "files": len(listing),
                          "generations": generations_in(listing)})
        self.ws.remove(copy)
        if request_file.exists():
            request_file.unlink()
        out = {"n": len(runs), "errors": errors, "timed_out": sum(1 for r in runs if r["timed_out"]),
               "path": "apply", "steps": steps, "index_dir_bytes_before": steps[0]["index_dir_bytes"],
               "index_dir_bytes_after": steps[-1]["index_dir_bytes"], "files_after": steps[-1]["files"],
               "generations_after": steps[-1]["generations"], "runs": runs}
        out.update(self.per_run(runs))
        return out

    def floor_cell(self, cell: dict) -> dict:
        """Ruling 35: the harness's own floor for a `serve` cell: ServeSession against a stand-in server (a small C
        program, compiled here) that answers every request line at once with a fixed line of 939 bytes."""
        source = self.ws.work / "standin.c"
        binary = self.ws.work / "standin"
        source.write_text(
            "#include <unistd.h>\n#include <string.h>\n"
            "int main(void) { static char in[65536]; static char out[939]; memset(out, 'x', 938); out[0] = '{';\n"
            "  out[937] = '}'; out[938] = '\\n'; ssize_t n;\n"
            "  while ((n = read(0, in, sizeof in)) > 0) { for (ssize_t i = 0; i < n; i++) if (in[i] == '\\n') "
            "write(1, out, 939); }\n  return 0; }\n", encoding="utf-8")
        built = run_plain(["cc", "-O2", "-o", binary, source], 120)
        if built.returncode != 0:
            return {"n": 0, "errors": 0, "not_measured": "not measured: no C compiler could build the stand-in server"}
        session = ServeSession(binary, self.ws.work, TIME_LIMITS["serve"])
        times, errors = [], 0
        try:
            session.call("find", {"query": "floor", "mode": "words", "page_size": 20})  # the unmeasured request
            for _ in range(cell["runs"]):
                elapsed, response = session.call("find", {"query": "floor", "mode": "words", "page_size": 20})
                if not response:
                    errors += 1
                    break
                times.append(elapsed)
        finally:
            session.close()
        return {"n": len(times), "errors": errors, "timed_out": 0, "request_us": summarize(times),
                "request_us_all": [round(t, 1) for t in times], "response_bytes": 939, "unmeasured_first_request": 1,
                "what": "ServeSession against a stand-in server that answers each line at once with 939 bytes"}

    # ---- the consumer application's shape (ruling 9, 24)
    def slices_cell(self, cell: dict) -> dict:
        """`slices_shape.py` once per run in a child of its own: `cell["slices"]` slices of `cell["files"]` new small files
        onto an index that starts empty. Per slice and per run: wall time, bytes written, index bytes, footprint."""
        if cell["mode"].startswith("library") and (sys.platform != "darwin" or not self.library.exists()):
            return {"n": 0, "errors": 0, "not_measured": "not measured: the macOS library is not at %s (or this is not macOS)" % (
                "the committed path" if self.library == LIBRARY_DEFAULT else "the path given")}
        runs = []
        work = self.ws.work / "slices"
        for _ in range(cell["runs"]):
            self.ws.remove(work)
            argv = [sys.executable, "-I", SCRIPTS / "slices_shape.py", cell["mode"], "--work", work,
                    "--slices", cell["slices"], "--files", cell["files"]]
            if cell["mode"].startswith("library"):
                argv += ["--library", self.library]
                if cell.get("keep_generations"):
                    argv += ["--keep-generations", cell["keep_generations"]]
            try:
                r = run_child(argv, TIME_LIMITS["slices"], keep_stdout=True, tmp_dir=self.ws.tmp)
            finally:
                self.ws.remove(work)
            stopped = False
            try:
                document = json.loads(r.pop("stdout", "").strip().splitlines()[-1])
                r["slices"] = document["slices"]
                stopped = bool(document.get("stopped_over_2gb"))
            except (ValueError, IndexError, KeyError):
                r["slices"] = []
            r["stopped_over_2gb_at_slice"] = len(r["slices"]) if stopped else None
            r.pop("stderr", None)
            runs.append(r)
            if stopped:
                break  # ruling 31: reported with the slice it reached, not retried
            if r["returncode"] != 0 or r["timed_out"] or len(r["slices"]) != cell["slices"]:
                r["returncode"] = r["returncode"] or 1
                break
        per_slice = []
        for i in range(cell["slices"]):
            rows = [r["slices"][i] for r in runs if len(r["slices"]) > i]
            entry = {"slice": i + 1, "files": cell["files"]}
            for key in ("wall_ms", "after_write_open_ask_close_ms", "storage_written_bytes", "index_dir_changed_bytes",
                        "index_dir_bytes", "footprint_bytes", "peak_footprint_bytes"):
                values = [row[key] for row in rows if key in row]
                if values:
                    entry[key] = summarize(values)
            per_slice.append(entry)
        out = {"n": len(runs), "mode": cell["mode"], "slices_planned": cell["slices"], "files_per_slice": cell["files"],
               "errors": sum(1 for r in runs if r["returncode"] != 0 or r["timed_out"]),
               "timed_out": sum(1 for r in runs if r["timed_out"]), "per_slice": per_slice, "runs": runs,
               "stopped_over_2gb_at_slice": [r.get("stopped_over_2gb_at_slice") for r in runs],
               "what": cell["note"]}
        out.update(self.per_run(runs))
        return out

    # ---- sampling cells
    def sample_cell(self, cell: dict) -> dict:
        name, case = cell["folder"], cell["case"]
        index = self.ensure_index(name)
        groups = SAMPLE_GROUPS[case]
        samples, errors = [], 0
        requests = [r for r in self.requests(name) if (case != "serve-scan" or r["kind"] == "scan")
                    and (case != "serve-search" or r["kind"] != "scan")]
        if case == "direct-search":
            folder = self.ws.folder(name)
            for i in range(cell["runs"]):
                out = self.ws.tmp / ("sample-%d.txt" % i)
                CHILD_STARTS[0] += 1
                target = subprocess.Popen([self.sample_engine.binary, "search", folder, requests[0]["text"]],
                                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, env=clean_env(), start_new_session=True)
                text, code = self.run_sample(target.pid, out, SAMPLE_SECONDS + 5)
                target.wait(timeout=60)
                samples.append(dict(parse_sample(text, groups), sample_exit=code))
                errors += 1 if code != 0 else 0
        else:
            session = self.sample_engine.open_session(index, TIME_LIMITS["serve"])
            try:
                calls = [self.engine.session_call(name, "scan" if case == "serve-scan" else "search_knowledge", r)
                         for r in requests]
                for method, params in calls * 3:
                    session.call(method, params)  # warm-up, not sampled
                for i in range(cell["runs"]):
                    out = self.ws.tmp / ("sample-%d.txt" % i)
                    CHILD_STARTS[0] += 1
                    sampler = subprocess.Popen(["sample", str(session.proc.pid), str(SAMPLE_SECONDS), "1", "-file",
                                                str(out)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                               stderr=subprocess.DEVNULL, start_new_session=True)
                    sent = 0
                    until = time.time() + SAMPLE_SECONDS + 0.5
                    while time.time() < until:
                        for method, params in calls:
                            session.call(method, params)
                            sent += 1
                    code = sampler.wait(timeout=120)
                    text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
                    samples.append(dict(parse_sample(text, groups), sample_exit=code, requests_sent=sent))
                    errors += 1 if code != 0 else 0
                    if out.exists():
                        out.unlink()
            finally:
                session.close()
        return {"n": len(samples), "case": case, "errors": errors, "timed_out": 0, "samples": samples,
                "sample_seconds": SAMPLE_SECONDS, "interval_ms": 1, "sample_binary": "ReleaseSafe build made only for sampling",
                "distinct_requests": len(requests)}

    def run_sample(self, pid: int, out: Path, limit_s: float):
        CHILD_STARTS[0] += 1
        sampler = subprocess.Popen(["sample", str(pid), str(SAMPLE_SECONDS), "1", "-file", str(out)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
        try:
            code = sampler.wait(timeout=limit_s)
        except subprocess.TimeoutExpired:
            _kill_group(sampler.pid)
            code = sampler.wait()
        text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
        if out.exists():
            out.unlink()
        return text, code

    # ---- answer
    def answer_cell(self, cell: dict) -> dict:
        name, way, kind = cell["folder"], cell["way"], cell["kind"]
        index = self.ensure_index(name)
        folder = self.ws.folder(name)
        requests = [r for r in self.requests(name) if r["kind"] == kind]
        if not requests:  # a band the folder has no word for is printed empty, never filled with the nearest word
            return {"n": 0, "way": way, "kind": kind, "errors": 0, "timed_out": 0, "empty": True,
                    "note": "no word of this folder is in this band"}
        minimum = cell["min_requests"]
        rounds = max(1, math.ceil(minimum / len(requests)))
        if way.startswith("serve-"):
            out = self.serve_requests(name, way[len("serve-"):], kind, requests, rounds, index, minimum)
        else:
            out = self.process_requests(name, way, kind, requests, rounds, index, folder, cell.get("cap_requests"))
        if self.engine.name != "searchd" and name == "judged-local":
            out["tamil_note"] = TAMIL_NOTES[self.engine.name]  # ruling 21
        return out

    def process_requests(self, name, way, kind, requests, rounds, index, folder, cap=None) -> dict:
        runs, errors = [], 0
        if cap:  # ruling 14: this many requests, the band's requests in turn
            order = [(0, requests[i % len(requests)]) for i in range(cap)]
        else:
            order = [(rnd, r) for rnd in range(rounds) for r in requests]
        # ruling 22: one unmeasured request of the same kind before the timed ones (reads the index or folder in)
        self.engine.run_request(name, way, order[0][1], index, folder, self.ws.tmp)
        for position, (rnd, request) in enumerate(order):
            r = self.engine.run_request(name, way, request, index, folder, self.ws.tmp)
            r["request"] = request["id"]
            runs.append(r)
            if r["returncode"] != 0 or r["timed_out"]:
                errors += 1
        out = {"n": len(runs), "way": way, "kind": kind, "distinct_requests": len(requests), "rounds": rounds,
               "unmeasured_warmup_requests": 1, "capped_requests": cap, "errors": errors, "timed_out": sum(1 for r in runs if r["timed_out"]),
               "stdout_bytes": summarize(r["stdout_bytes"] for r in runs), "runs": runs}
        out.update(self.per_run(runs))
        return out

    def serve_requests(self, name, tool, kind, requests, rounds, index, minimum=None) -> dict:
        limit = TIME_LIMITS["serve"]
        session = self.engine.open_session(index, limit)
        times, errors, bytes_out = [], 0, []
        resident = None
        try:
            method, params = self.engine.session_call(name, tool, requests[0])
            session.call(method, params)  # the unmeasured request
            for _ in range(rounds):
                for request in requests:
                    method, params = self.engine.session_call(name, tool, request)
                    elapsed, response = session.call(method, params)
                    if not response:
                        errors += 1
                        raise SystemExit("serve closed its output (timed out: %s)" % session.timed_out)
                    times.append(elapsed)
                    bytes_out.append(len(response))
                    if b'"error"' in response[:80]:
                        errors += 1
            resident = session.resident_bytes()
        finally:
            usage = session.close()
        return {"n": len(times), "way": "serve-" + tool, "kind": kind, "distinct_requests": len(requests),
                "rounds": rounds, "minimum_requests": minimum, "unmeasured_first_request": 1, "errors": errors,
                "timed_out": 1 if usage["timed_out"] else 0,
                "request_us": summarize(times), "request_us_all": [round(t, 1) for t in times],
                "response_bytes": summarize(bytes_out),
                "resident_bytes_after_last_request": resident if resident is not None else NOT_MEASURED_DISK,
                "peak_rss_bytes_at_exit": usage["maxrss_bytes"],
                "process": {k: usage[k] for k in usage if k not in ("wall_ms",)}}


# ----------------------------------------------------------------------------------------------------------------
# Sampling (ruling 7 and 16): macOS `sample`, on a build made only for sampling
# ----------------------------------------------------------------------------------------------------------------

SAMPLE_SECONDS = 3
# Per case: the frames whose inclusive sample count is reported (the top-most match on each path is counted, so a
# frame inside another match is not counted twice within one group). `idle` is the wait for the next request.
# `nested` groups lie inside another group and are left out of the residual.
SAMPLE_GROUPS = {
    "serve-search": {"idle": ("Io.Reader.takeDelimiter",),
                     "finding": ("service.Service.searchKnowledgeTraced",),
                     "building_answer_json": ("json.Stringify", "report.write", "Io.Writer.printFloat"),
                     "snapshot_check_per_request": ("rpc.Current.refresh",),
                     "writing_response": ("rpc.writeFallible", "Io.File.Writer.drain", "Io.Writer.defaultFlush")},
    "serve-scan": {"idle": ("Io.Reader.takeDelimiter",),
                   "scan_operation": ("ops.scan",),
                   "reading_stored_source (inside scan_operation)": ("scan.IndexContext.read",),
                   "snapshot_check_per_request": ("rpc.Current.refresh",),
                   "writing_response": ("rpc.writeFallible", "Io.File.Writer.drain", "Io.Writer.defaultFlush")},
    "direct-search": {"building_in_memory_index": ("apply.applyParsed",),
                      "opening_snapshot_and_query": ("snapshot_open", "engine.Engine", "service.Service"),
                      "writing_answer": ("json.Stringify", "report.", "rpc.write")},
}
SAMPLE_NESTED = ("reading_stored_source (inside scan_operation)",)
SAMPLE_NODE = re.compile(r"^([ +!:|]*?)(\d+) (.*?)  (?:\(in |\[)")


def parse_sample(text: str, groups: dict) -> dict:
    """Counts from the call graph of one `sample` report: the samples of the main thread (`total`) and, per group,
    the inclusive samples of the top-most frames whose name starts with one of the group's prefixes."""
    lines = text.split("\n")
    if "Call graph:" not in lines:
        return {"total": 0, "groups": {}, "other": 0}
    nodes = []
    for line in lines[lines.index("Call graph:") + 1:]:
        if not line.strip():
            break
        m = SAMPLE_NODE.match(line)
        if m:
            nodes.append((len(m.group(1)), int(m.group(2)), m.group(3)))
    if not nodes:
        return {"total": 0, "groups": {}, "other": 0}
    totals = {name: 0 for name in groups}
    stacks = {name: [] for name in groups}  # per group: the depths of the open matching frames
    for depth, count, frame in nodes:
        for name, prefixes in groups.items():
            stack = stacks[name]
            while stack and stack[-1] >= depth:
                stack.pop()
            if not stack and frame.startswith(prefixes):
                totals[name] += count
                stack.append(depth)
    total = nodes[0][1]
    shares = sum(v for k, v in totals.items() if k not in SAMPLE_NESTED)
    return {"total": total, "groups": totals, "other": total - shares}


def key_values(text: str) -> dict:
    """`key=value` integers of the engine's one summary line: counts only."""
    return {k: int(v) for k, v in re.findall(r"\b([a-z_]+)=(\d+)\b", text)}


def counts_only(text: str) -> dict:
    """The `--update` report's counts: the integer fields of its JSON (path lists are dropped)."""
    try:
        data = json.loads(text)
    except ValueError:
        return key_values(text)
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, int) and not isinstance(v, bool)}


def clone_directory(source: Path, target: Path) -> None:
    """A copy of an index directory: a copy-on-write clone where the file system has one (macOS), else a plain copy."""
    CHILD_STARTS[0] += 1
    command = ["cp", "-c", "-R", str(source), str(target)] if sys.platform == "darwin" else \
        ["cp", "-R", str(source), str(target)]
    done = subprocess.run(command, capture_output=True)
    if done.returncode != 0:
        shutil.copytree(str(source), str(target))


class Mutation:
    """One way of changing a generated folder, applied before a run and put back after it (content, modification
    time and name), so every run starts from the folder the index was built from."""

    def __init__(self, folder: Path, op: str, quick: bool):
        self.folder = Path(folder)
        self.op = op
        self.saved = []  # (path, bytes, mtime_ns) for changed and deleted files
        self.renamed = []
        paths = [p for p in readable_files(self.folder) if os.access(os.path.join(str(folder), p), os.R_OK)]
        self.paths = paths
        step = 100
        picks = [paths[i] for i in range(7, len(paths), step)]
        if quick and len(picks) < 2:
            picks = paths[:2]
        small = [p for p in paths if os.lstat(os.path.join(str(folder), p)).st_size < 8192]
        self.small = small[len(small) // 3]
        # the largest file that stays under the limit when a line is appended (one over it would be reported too large)
        largest = max((p for p in paths if os.lstat(os.path.join(str(folder), p)).st_size <= CAP_BYTES - 512),
                      key=lambda p: (os.lstat(os.path.join(str(folder), p)).st_size, p))
        self.targets = {"nothing": [], "one-small": [self.small], "one-large": [largest], "pct-change": picks,
                        "first-file": [paths[0]], "middle-file": [paths[len(paths) // 2]], "last-file": [paths[-1]],
                        "pct-delete": picks, "one-rename": [self.small], "pct-rename": picks}[op]
        self.description = {"nothing": "no file touched", "one-small": "one small file gets one line appended",
                            "first-file": "the first file by path gets one line appended",
                            "middle-file": "the middle file by path gets one line appended",
                            "last-file": "the last file by path gets one line appended",
                            "one-large": "the largest readable file that stays under the limit (%d bytes) gets one line appended" % (
                                os.lstat(os.path.join(str(folder), largest)).st_size),
                            "pct-change": "%d files (every 100th) get one line appended" % len(picks),
                            "pct-delete": "%d files (every 100th) deleted" % len(picks),
                            "one-rename": "one small file renamed, content unchanged",
                            "pct-rename": "%d files (every 100th) renamed, content unchanged" % len(picks)}[op]

    def full(self, relative: str) -> str:
        return os.path.join(str(self.folder), relative)

    def apply(self) -> None:
        for number, relative in enumerate(self.targets):
            full = self.full(relative)
            st = os.lstat(full)
            if self.op in ("one-rename", "pct-rename"):
                stem, dot, extension = full.rpartition(".")
                target = stem + "-renamed" + dot + extension
                os.rename(full, target)
                self.renamed.append((full, target))
                continue
            with open(full, "rb") as handle:
                data = handle.read()
            self.saved.append((full, data, st.st_mtime_ns))
            if self.op == "pct-delete":
                os.unlink(full)
            else:
                with open(full, "ab") as handle:
                    handle.write(("\nchanged line number %d\n" % number).encode())

    def request(self) -> dict:
        """The `apply` request a host would send for the change just applied: `change` with the new content
        (base64) for a changed file, `remove` for a deleted one, on the root `index` gave the folder."""
        import base64
        changes = []
        for relative in self.targets:
            if self.op == "pct-delete":
                changes.append({"op": "remove", "root_id": "r-legacy", "path": relative})
                continue
            with open(self.full(relative), "rb") as handle:
                data = handle.read()
            changes.append({"op": "change", "root_id": "r-legacy", "path": relative,
                            "content_base64": base64.b64encode(data).decode("ascii")})
        return {"changes": changes}

    def revert(self) -> None:
        for source, target in reversed(self.renamed):
            os.rename(target, source)
        self.renamed = []
        for full, data, mtime in reversed(self.saved):
            with open(full, "wb") as handle:
                handle.write(data)
            os.utime(full, ns=(mtime, mtime))
        self.saved = []


# ----------------------------------------------------------------------------------------------------------------
# The machine, the output tables
# ----------------------------------------------------------------------------------------------------------------

def sysctl(name: str):
    try:
        done = subprocess.run(["sysctl", "-n", name], capture_output=True, text=True, timeout=10)
        return done.stdout.strip() if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def filesystem_of(path: Path):
    try:
        done = subprocess.run(["mount"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    best, kind = "", None
    for line in done.stdout.splitlines():
        m = re.match(r"^\S+ on (.+?) \((\w+)", line)
        if m and str(path).startswith(m.group(1)) and len(m.group(1)) > len(best):
            best, kind = m.group(1), m.group(2)
    return kind


def git_head():
    try:
        done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=20)
        dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "zig", "scripts", "tests"],
                               capture_output=True, text=True, timeout=20).stdout.strip() != ""
        return {"commit": done.stdout.strip(), "tracked_tree_changed": dirty}
    except (OSError, subprocess.TimeoutExpired):
        return {"commit": None}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(str(path), "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def environment(searchd: Path, scratch: Path, quick: bool) -> dict:
    memory = sysctl("hw.memsize")
    return {"schema": SCHEMA, "searchd_sha256": sha256_file(searchd), "source": git_head(),
            "system": platform.system(), "release": platform.release(), "machine": platform.machine(),
            "model": sysctl("hw.model"), "memory_bytes": int(memory) if memory else None,
            "cpu_count": os.cpu_count(), "python": platform.python_version(), "file_system": filesystem_of(scratch),
            "quick": quick}


def load_cells(out_dir: Path) -> list:
    folder = Path(out_dir) / "cells"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))] if folder.exists() else []


def fmt(value, scale: float = 1.0, digits: int = 1) -> str:
    if value is None:
        return "-"
    return ("%." + str(digits) + "f") % (value / scale)


def stat_row(stat: dict, scale: float = 1.0, digits: int = 1) -> str:
    if not stat or stat.get("n", 0) == 0:
        return "- | - | - | -"
    return " | ".join(fmt(stat[k], scale, digits) for k in ("p50", "p95", "min", "max"))


def mb(value) -> str:
    return fmt(value, 1e6, 1)


def warm_text(c: dict) -> str:
    w = c.get("warm") or {}
    if w.get("warm") is None:
        return "n/a"
    return "warm" if w["warm"] else "NOT WARM"


def read_text(c: dict) -> str:
    """The median storage read of a cell (MB), or a reason; for a serve cell the counter at exit is not per request."""
    if "disk_read_bytes" in c:
        return mb(c["disk_read_bytes"]["p50"])
    return "n/a (serve)" if "request_us" in c else "not measured"


def size_by_section_lines(rows: list) -> list:
    """One table: each build cell's index directory by file (`scripts/index_size_budget.py budget`, stored in the
    cell as `index_size_budget`): bytes and share of the directory. The parts of each file are in the cell's JSON."""
    lines = ["", "### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)",
             "", label_header(rows), "", "| cell | file | bytes | share of index |", "| --- | --- | ---: | ---: |"]
    for c in rows:
        budget = c.get("index_size_budget")
        if not budget:
            lines.append("| %s | not measured: the cell holds no split (taken before S7-T3a) | - | - |" % c["id"])
        elif not budget.get("available"):
            lines.append("| %s | not measured: %s | - | - |" % (c["id"], budget.get("reason", "the budget script failed")))
        else:
            total = sum(f["bytes"] for f in budget["files"])
            for f in budget["files"]:
                if f["bytes"]:
                    lines.append("| %s | %s | %s | %.2f %% |" % (c["id"], f["file"], "{:,}".format(f["bytes"]),
                                                               100.0 * f["bytes"] / total))
            lines.append("| %s | **total** | **%s** | 100 %% |" % (c["id"], "{:,}".format(total)))
    return lines


def group_titles(engine: str):
    """The table titles of an engine: (start title, ((group, title), ...))."""
    if engine == "searchd":
        return ("Process start: `searchd --help`, a call that does no work (wall ms)",
                (("build", "Build: `searchd index <folder> --out <new dir>` (wall ms)"),
                 ("update", "Update: `searchd index <folder> --out <copy of the starting index> --update` (wall ms)"),
                 ("apply", "Update: `searchd apply <copy> --changes <request file>`, the changes handed over (wall ms)"),
                 ("applyserve", "Update: one `apply_changes` request to `searchd serve --allow-write` (request time at the client, ms)"),
                 ("keepgen", "Update with `--keep-generations 1` (wall ms)")))
    return ("Process start: `fts5_comparator.py start`, a call that does no work (wall ms)",
            (("build", "Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)"),
             ("update", "Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)"),
             ("apply", "Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)"),
             ("applyserve", "Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)")))


def tables(cells: list, planned_ids=None, quick: bool = False) -> str:
    """Markdown tables from the cell files: the engine's, then one block for each comparator, then the slices (S7-T4).
    A cell with no `engine` key is the engine's (`searchd`)."""
    own = [c for c in cells if c.get("engine", "searchd") == "searchd" and c.get("group") != "slices"]
    text = engine_tables(own, [i for i in (planned_ids or []) if not i.startswith(ENGINE_PREFIXES + ("slices/",))], quick)
    for engine in ENGINES[1:]:
        mine = [c for c in cells if c.get("engine") == engine and c.get("group") != "slices"]
        if not mine:
            continue
        text += "\n## %s (a comparator: its cells carry its name)\n\n" % engine
        text += engine_tables(mine, [i for i in (planned_ids or []) if i.startswith(engine + "/")], quick, engine)
        text += passages_table(mine)
    sliced = [c for c in cells if c.get("group") == "slices"]
    if sliced:
        text += "\n" + slices_table(sliced)
    return text


def passages_table(rows: list) -> str:
    rows = [c for c in rows if c["group"] == "build" and c.get("passages_check")]
    if not rows:
        return ""
    lines = ["", "### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)", "",
             "| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |",
             "| --- | ---: | ---: | --- | --- | ---: | ---: |"]
    for c in rows:
        k = c["passages_check"]
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            c["id"], k.get("comparator_passages"), k.get("engine_passages"), "yes" if k.get("equal") else "NO",
            k.get("way"), mb(k.get("check_peak_rss_bytes")), fmt(k.get("check_wall_ms"))))
    lines += ["", "The comparator's own two clocks inside a build (p50 ms): " + "; ".join(
        "%s: cut %s, SQLite %s, inside the child %s" % (c["id"], fmt(c["comparator_clocks_ms"]["python_cut_ms"].get("p50")),
                                                      fmt(c["comparator_clocks_ms"]["sqlite_ms"].get("p50")),
                                                      fmt(c["comparator_clocks_ms"]["inside_ms"].get("p50")))
        for c in rows if c.get("comparator_clocks_ms")), ""]
    return "\n".join(lines) + "\n"


def slices_table(rows: list) -> str:
    lines = ["### The consumer application's shape: slices of new small files onto an index that starts empty (per slice, p50 over the runs)", "",
             label_header(rows), "",
             "| cell | label | slice | files | write ms (p50) | p95 | open, ask, close ms (p50) | storage written MB (p50) | bytes changed in the index dir (the newest generation; the whole database file for the comparator) | index dir bytes (the whole directory) | peak footprint MB (lifetime high-water) | load start -> end |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for c in rows:
        if c.get("not_measured"):
            lines.append("| %s | %s | - | - | %s | - | - | - | - | - | - | %s -> %s |" % (
                c["id"], c["label"], c["not_measured"], c["load_average_before"][0], c["load_average_after"][0]))
            continue
        for e in c["per_slice"]:
            def p50(key):
                return (e.get(key) or {}).get("p50")
            lines.append("| %s | %s | %d | %d | %s | %s | %s | %s | %s | %s | %s | %s -> %s |" % (
                c["id"], c["label"], e["slice"], e["files"], fmt(p50("wall_ms"), 1, 2),
                fmt((e.get("wall_ms") or {}).get("p95"), 1, 2), fmt(p50("after_write_open_ask_close_ms"), 1, 2),
                mb(p50("storage_written_bytes")), "{:,}".format(int(p50("index_dir_changed_bytes") or 0)),
                "{:,}".format(int(p50("index_dir_bytes") or 0)),
                mb(p50("peak_footprint_bytes")), c["load_average_before"][0], c["load_average_after"][0]))
    return "\n".join(lines) + "\n"


def engine_tables(cells: list, planned_ids=None, quick: bool = False, engine: str = "searchd") -> str:
    """Markdown tables from the cell files: baseline, loaded and quick cells are printed, each table headed by its
    label counts and load range; the counts of cells still labelled trial, of cells not run and of cells not warm
    are said first."""
    shown = [c for c in cells if c["label"] in ("baseline", "loaded", "quick")]
    trial = [c for c in cells if c["label"] == "trial"]
    present = {c["id"] for c in cells}
    missing = [i for i in (planned_ids or []) if i not in present]
    not_warm = [c for c in shown if (c.get("warm") or {}).get("warm") is False]
    lines = ["%d baseline and %d loaded cells printed%s; %d cells still labelled trial (kept, rerun with `--rerun-trials`, "
             "not printed); %d planned cells not run; %d printed cells marked NOT WARM (median storage read above %d %% "
             "of the index directory or source folder and above %d KiB)." % (
                 sum(1 for c in shown if c["label"] == "baseline"), sum(1 for c in shown if c["label"] == "loaded"),
                 ", %d quick cells" % sum(1 for c in shown if c["label"] == "quick")
                 if any(c["label"] == "quick" for c in shown) else "", len(trial), len(missing), len(not_warm),
                 int(WARM_SHARE * 100), WARM_FLOOR // 1024)]
    start = [c for c in shown if c["group"] == "start"]
    start_title, groups = group_titles(engine)
    if start:
        lines += ["", "### " + start_title, "",
                  label_header(start), "",
                  "| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |",
                  "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
        for c in start:
            w = c["wall_ms"]
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s -> %s |" % (
                c["id"], c["label"], c["n"], fmt(w["p50"], 1, 2), fmt(w["p95"], 1, 2), fmt(w["min"], 1, 2),
                fmt(w["max"], 1, 2), mb(c["peak_rss_bytes"]["p50"]), read_text(c), c["load_average_before"][0],
                c["load_average_after"][0]))
        lines += ["",
                  "The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include "
                  "this cost: a reader can take its p50 off theirs."]
    for group, title in groups:
        rows = [c for c in shown if c["group"] == group]
        if not rows:
            continue
        lines += ["", "### %s" % title, "", label_header(rows), ""]
        if group == "build":
            lines += ["| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | "
                      "index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |",
                      "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
            for c in rows:
                w = c["wall_ms"]
                cpu = c["user_cpu_ms"]["p50"] + c["sys_cpu_ms"]["p50"]
                lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s -> %s |" % (
                    c["id"], c["label"], warm_text(c), c["n"], fmt(w["p50"]), fmt(w["p95"]), fmt(w["min"]),
                    fmt(w["max"]), fmt(cpu, 1, 0), mb(c["peak_rss_bytes"]["p50"]), "{:,}".format(c["index_bytes"]["p50"]),
                    mb(c["disk_written_bytes"]["p50"]) if "disk_written_bytes" in c else "not measured",
                    read_text(c), c["load_average_before"][0], c["load_average_after"][0]))
        else:
            lines += ["| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | "
                      "written in index dir (p50) | per touched file | index dir before -> after | "
                      "generations after | storage read MB (p50) | request file bytes | load start -> end |",
                      "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |"]
            for c in rows:
                if c.get("not_measured"):
                    lines.append("| %s | %s | n/a | 0 | - | - | - | - | - | - | - | - | - | - | - | %s | %s -> %s |" % (
                        c["id"], c["label"], c["not_measured"], c["load_average_before"][0], c["load_average_after"][0]))
                    continue
                w = c["wall_ms"]
                written = c["bytes_written_to_index_dir"]["p50"]
                touched = c.get("files_touched") or 0
                per = "{:,}".format(int(round(written / float(touched)))) if touched else "no file touched"
                lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s -> %s | %s | %s | %s | %s -> %s |" % (
                    c["id"], c["label"], warm_text(c), c["n"], touched, fmt(w["p50"]), fmt(w["p95"]), fmt(w["min"]),
                    fmt(w["max"]), mb(c["peak_rss_bytes"]["p50"]), "{:,}".format(written), per,
                    "{:,}".format(c["index_bytes_before"]["p50"]), "{:,}".format(c["index_bytes_after"]["p50"]),
                    c.get("generations_in_directory_after"), read_text(c),
                    c.get("request_bytes", "none (no request file)"),
                    c["load_average_before"][0], c["load_average_after"][0]))
    build_rows = [c for c in shown if c["group"] == "build"]
    if build_rows:
        lines += size_by_section_lines(build_rows)
    rows = [c for c in shown if c["group"] == "sharing"]
    if rows:
        lines += ["", "### Sharing between generations: after one `index --update`, how much of each new section file the old "
                  "one holds by a common prefix and suffix", "", label_header(rows), "",
                  "| cell | label | new sections bytes | shared by prefix and suffix | share | byte-identical sections | "
                  "files written in index dir | old generation files touched | per section (shared / size, bytes) |",
                  "| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |"]
        for c in rows:
            per = "; ".join("%s %s / %s" % (k, "{:,}".format(v["shared_bytes"]), "{:,}".format(v["size_new"]))
                            for k, v in c["sections"].items())
            lines.append("| %s | %s | %s | %s | %.1f %% | %s | %s | %s | %s |" % (
                c["id"], c["label"], "{:,}".format(c["new_sections_bytes"]), "{:,}".format(c["shared_bytes"]),
                100.0 * (c["shared_share"] or 0), ", ".join(c["identical_sections"]) or "none",
                c["files_written_to_index_dir"], c["old_generation_files_touched"], per))
    rows = [c for c in shown if c["group"] == "growth"]
    if rows:
        lines += ["", "### Growth: ten one-file updates through `searchd apply`, one after the other", "", label_header(rows), "",
                  "| cell | label | updates | index dir bytes before -> after | files before -> after | generations after | "
                  "wall p50 per update (ms) | load start -> end |", "| --- | --- | ---: | --- | --- | --- | ---: | --- |"]
        for c in rows:
            lines.append("| %s | %s | %s | %s -> %s | %s -> %s | %s | %s | %s -> %s |" % (
                c["id"], c["label"], c["n"], "{:,}".format(c["index_dir_bytes_before"]), "{:,}".format(c["index_dir_bytes_after"]),
                c["steps"][0]["files"], c["files_after"], c["generations_after"], fmt(c["wall_ms"]["p50"]),
                c["load_average_before"][0], c["load_average_after"][0]))
    rows = [c for c in shown if c["group"] == "floor"]
    if rows:
        lines += ["", "### Client floor for the `serve` cells: the harness against a stand-in server that answers at once (us)", "",
                  label_header(rows), "", "| cell | label | n | p50 | p95 | min | max | load start -> end |",
                  "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |"]
        for c in rows:
            if c.get("not_measured"):
                lines.append("| %s | %s | 0 | %s | - | - | - | %s -> %s |" % (c["id"], c["label"], c["not_measured"],
                                                                         c["load_average_before"][0], c["load_average_after"][0]))
                continue
            s = c["request_us"]
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s -> %s |" % (
                c["id"], c["label"], c["n"], fmt(s["p50"]), fmt(s["p95"]), fmt(s["min"]), fmt(s["max"]),
                c["load_average_before"][0], c["load_average_after"][0]))
        lines += ["", "The `serve` cells in the answering table include this floor: a reader can take its p50 off theirs."]
    rows = [c for c in shown if c["group"] == "answer"]
    if rows:
        lines += ["", "### Answering (process cells: wall ms per request, the cost of starting a process included; "
                  "serve cells: request time at the client, us)", "", label_header(rows), "",
                  "| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; "
                  "serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | "
                  "load start -> end |",
                  "| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |"]
        for c in rows:
            if c.get("empty"):
                lines.append("| %s | %s | n/a | 0 | - | - | - | - | - | - | - | - | empty band: %s | %s -> %s |" % (
                    c["id"], c["label"], c["note"], c["load_average_before"][0], c["load_average_after"][0]))
                continue
            if "request_us" in c:
                s, unit, memory = c["request_us"], "us", mb(c.get("peak_rss_bytes_at_exit"))
                resident = c.get("resident_bytes_after_last_request")
                resident = mb(resident) if isinstance(resident, int) else "not measured"
                note = "%d distinct requests, at least %s timed" % (c["distinct_requests"], c.get("minimum_requests"))
            else:
                s, unit, memory, resident = c["wall_ms"], "ms", mb(c["peak_rss_bytes"]["p50"]), "-"
                note = "%d distinct requests%s" % (c["distinct_requests"], ", capped at %d requests" % c["capped_requests"]
                                                    if c.get("capped_requests") else "")
            if c.get("tamil_note"):
                note += "; " + c["tamil_note"]
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s -> %s |" % (
                c["id"], c["label"], warm_text(c), c["n"], unit, fmt(s["p50"]), fmt(s["p95"]), fmt(s["min"]),
                fmt(s["max"]), memory, resident, read_text(c), note, c["load_average_before"][0],
                c["load_average_after"][0]))
    rows = [c for c in shown if c["group"] == "sample"]
    if rows:
        lines += ["", "### Sampled split (ReleaseSafe build made only for sampling; samples are 1 ms apart, 3 s each)", "",
                  label_header(rows), "",
                  "| cell | label | sample | total samples | idle or waiting | group counts (inclusive) | other |", "| --- | --- | ---: | ---: | ---: | --- | ---: |"]
        for c in rows:
            for i, smp in enumerate(c["samples"], 1):
                groups_ = smp["groups"]
                idle = groups_.get("idle", 0)
                rest = ", ".join("%s %d" % (k, v) for k, v in groups_.items() if k != "idle")
                lines.append("| %s | %s | %d | %d | %d | %s | %d |" % (c["id"], c["label"], i, smp["total"], idle, rest, smp["other"]))
    return "\n".join(lines).strip() + "\n"


def write_results(out_dir: Path, env: dict, planned_ids=None, quick: bool = False) -> None:
    cells = load_cells(out_dir)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "results.json").write_text(json.dumps({"environment": env, "cells": cells}, indent=1) + "\n",
                                                encoding="utf-8")
    (Path(out_dir) / "results-summary.json").write_text(
        json.dumps({"environment": env, "cells": [cell_summary(c) for c in cells]}, indent=1) + "\n", encoding="utf-8")
    labels = sorted({c["label"] for c in cells})
    header = "Labels in the cell files: %s. %d cells on disk.\n\n" % (", ".join(labels) or "none", len(cells))
    (Path(out_dir) / "tables.md").write_text(header + tables(cells, planned_ids, quick), encoding="utf-8")


def list_cells(cells: list, quick: bool) -> str:
    lines = ["%-48s %-7s %-10s %s" % ("cell", "group", "runs/min", "children")]
    total = 0
    for c in cells:
        runs = c.get("runs", c.get("min_requests"))
        children = c["children"]
        total += children or 0
        lines.append("%-48s %-7s %-10s %s%s" % (c["id"], c["group"], runs, children if children is not None else "n (one per request)",
                                                ("  " + c["note"]) if c["note"] else ""))
    lines.append("%d cells; %d fixed children besides the one-per-request cells" % (len(cells), total))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True, help="a directory outside the repository")
    parser.add_argument("--out", type=Path, default=None, help="results directory (default: SCRATCH/results[-quick])")
    parser.add_argument("--quick", action="store_true", help="tiny folders, two runs; every table says quick")
    parser.add_argument("--cells", default="", help="comma-separated patterns (fnmatch) of cell ids")
    parser.add_argument("--rerun-trials", action="store_true", help="rerun the cells whose label is trial")
    parser.add_argument("--rerun-loaded", action="store_true",
                        help="rerun the cells labelled loaded (and trial): the rerun owed on a restarted machine")
    parser.add_argument("--engines", default="searchd",
                        help="comma-separated: searchd (the default: S7-T3's cells, unchanged), fts5, and the labelled "
                             "variants fts5-nosync and fts5-tamil (judged folders only); the comparison names searchd,fts5")
    parser.add_argument("--library", type=Path, default=None,
                        help="the macOS library the slices cells use (default: the committed one)")
    parser.add_argument("--sample-searchd", type=Path, default=None,
                        help="a ReleaseSafe searchd made only for sampling (the sample cells need it, and macOS)")
    parser.add_argument("--load-limit", type=float, default=LOAD_LIMIT, help="baseline needs the 1-minute load below this")
    parser.add_argument("--runs", type=int, default=None, help="trials only: runs per build and update cell")
    parser.add_argument("--min-process", type=int, default=None, help="trials only: requests per process cell")
    parser.add_argument("--min-serve", type=int, default=None, help="trials only: requests per serve cell")
    parser.add_argument("--list", action="store_true", help="print the cells the pattern selects and stop")
    parser.add_argument("--make-folders", action="store_true", help="generate the six folders, print their stats, stop")
    parser.add_argument("--force", action="store_true", help="rerun cells already in the output directory")
    parser.add_argument("--clean", action="store_true", help="remove SCRATCH's generated folders, indexes and work")
    args = parser.parse_args(argv)
    if ROOT in Path(args.scratch).resolve().parents or Path(args.scratch).resolve() == ROOT:
        print("measured_baseline: --scratch must be outside the repository", file=sys.stderr)
        return 2
    ws = Workspace(args.scratch, args.quick)
    engines = tuple(e for e in args.engines.split(",") if e)
    unknown = [e for e in engines if e not in ENGINES]
    if unknown or not engines:
        print("measured_baseline: --engines names %s; known: %s" % (unknown or "nothing", ", ".join(ENGINES)), file=sys.stderr)
        return 2
    planned = select_engines(all_cells(args.quick, args.runs, args.min_process, args.min_serve, engines), engines)
    cells = select_cells(planned, args.cells)
    if args.list:
        print(list_cells(cells, args.quick))
        return 0
    if args.clean:
        ws.remove(ws.root)
        return 0
    searchd = Path(args.searchd).resolve()
    if not searchd.exists():
        print("measured_baseline: no such binary: %s" % searchd, file=sys.stderr)
        return 2
    ws.prepare()
    out_dir = args.out or (Path(args.scratch).resolve() / ("results-quick" if args.quick else "results"))
    runner = Runner(searchd, ws, out_dir, args.force, args.rerun_trials, args.sample_searchd, args.load_limit,
                    args.rerun_loaded, engines, args.library)
    env = environment(searchd, ws.root, args.quick)
    if args.make_folders:
        for name in FOLDERS:
            print(json.dumps(runner.folder_stats(name)))
        return 0
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "environment.json").write_text(json.dumps(env, indent=1) + "\n", encoding="utf-8")
    failed = 0
    for cell in cells:
        runner.run_cell(cell)
    write_results(out_dir, env, [c["id"] for c in planned], args.quick)
    for c in load_cells(out_dir):
        failed += c["errors"]
    print("cells in %s: %d; errors in them: %d" % (out_dir.name if hasattr(out_dir, "name") else out_dir,
                                                 len(load_cells(out_dir)), failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
