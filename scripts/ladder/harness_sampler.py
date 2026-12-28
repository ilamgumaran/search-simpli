"""What a process and its children cost (S9-T27 ruling 3).

macOS: `proc_pid_rusage` (RUSAGE_INFO_V4, as `scripts/measured_baseline.py`
reads it) for the footprint, resident size, processor time and the system's
count of bytes read and written; `proc_listchildpids` for the children; a walk
of the folders for the bytes on disk by file kind. What cannot be measured is
listed in `unmeasured`; no counter is printed as zero for that reason.
"""

from __future__ import annotations

import ctypes
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

import measured_baseline as mb  # noqa: E402  (the RUSAGE structure, the exit wait, libproc)

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402

KINDS = (("documents", r"documents-\d+\.hybseg"), ("lexical", r"lexical-\d+\.hyblex"),
         ("source", r"source-\d+\.hybsrc"), ("state", r"state-\d+\.hybstate"), ("profile", r"profile-\d+\.hybprf"),
         ("filenames", r"filenames-\d+\.hybseg"), ("filename_lexical", r"filename-lexical-\d+\.hyblex"),
         ("manifest", r"MANIFEST"), ("writer_lock", r"WRITER\.LOCK"), ("index_state", r"INDEX-STATE\.json"),
         ("scratch", r"ss-tmp-[0-9a-f]{16}\.part"))
NOT_ELSEWHERE = ("process footprint, resident size, processor seconds and bytes read and written by the system's "
                 "count (needs macOS proc_pid_rusage)")
ALWAYS_UNMEASURED = (
    "scratch files the engine unlinks at once: the folder walk cannot see them; only the system's write count does",
    "a child that starts and ends between two samples",
    "bytes read that the file cache served (the system counts bytes from the device)",
    "memory pressure, temperature and unified memory used by a graphics processor")


def kind_of(name: str) -> str:
    for kind, pattern in KINDS:
        if re.fullmatch(pattern, name):
            return kind
    return "other"


def listing(folder: Path) -> dict:
    """relative name -> (bytes, modification time ns) of every file under `folder`."""
    out = {}
    for directory, _dirs, names in os.walk(str(folder)):
        for name in names:
            full = os.path.join(directory, name)
            try:
                stat = os.lstat(full)
            except OSError:
                continue
            out[os.path.relpath(full, str(folder))] = (stat.st_size, stat.st_mtime_ns)
    return out


def by_kind(files: dict) -> dict:
    out = {}
    for name, (size, _mtime) in files.items():
        kind = kind_of(os.path.basename(name))
        out[kind] = out.get(kind, 0) + size
    return out


class _Timebase(ctypes.Structure):
    _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]


def _tick_ns() -> float:
    if sys.platform != "darwin":
        return 1.0
    libc = ctypes.CDLL(None)
    base = _Timebase()
    libc.mach_timebase_info(ctypes.byref(base))
    return base.numer / base.denom


def usage_of(pid: int):
    lib = mb._libproc()
    if not lib:
        return None
    info = mb._RusageV4()
    if lib.proc_pid_rusage(pid, 4, ctypes.byref(info)) != 0:
        return None
    tick = _tick_ns()
    return {"footprint": info.ri_phys_footprint, "lifetime_footprint": info.ri_lifetime_max_phys_footprint,
            "resident": info.ri_resident_size, "cpu_seconds": (info.ri_user_time + info.ri_system_time) * tick / 1e9,
            "read_bytes": info.ri_diskio_bytesread, "written_bytes": info.ri_diskio_byteswritten,
            "logical_written_bytes": info.ri_logical_writes}


def children_of(pid: int) -> list:
    lib = mb._libproc()
    if not lib:
        return []
    buffer = (ctypes.c_int * 512)()
    count = lib.proc_listchildpids(pid, buffer, ctypes.sizeof(buffer))
    return [buffer[i] for i in range(max(0, min(count, 512))) if buffer[i] > 0]


def tree(pid: int) -> list:
    seen, queue = [], [pid]
    while queue:
        current = queue.pop()
        if current in seen:
            continue
        seen.append(current)
        queue.extend(children_of(current))
    return seen


class Sampler:
    """Samples `pid` and its children, and the bytes of `folders`, every `interval` seconds until `stop`. With
    `memory_line`, a process tree whose physical footprint passes that many bytes is killed (`passed_line`)."""

    def __init__(self, pid: int, folders=(), interval: float = 0.05, memory_line: int = None):
        self.pid, self.folders, self.interval = pid, [Path(f) for f in folders], interval
        self.memory_line, self.passed_line = memory_line, False
        self.timed_out = False
        self.per_pid: dict = {}
        self.peak_tree_footprint = self.peak_tree_resident = 0
        self.peak_disk = self.peak_scratch = 0
        self.peak_by_kind: dict = {}
        self.samples = 0
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def sample_folders(self) -> None:
        total, kinds = 0, {}
        for folder in self.folders:
            for kind, size in by_kind(listing(folder)).items():
                kinds[kind] = kinds.get(kind, 0) + size
                total += size
        self.peak_disk = max(self.peak_disk, total)
        self.peak_scratch = max(self.peak_scratch, kinds.get("scratch", 0))
        for kind, size in kinds.items():
            self.peak_by_kind[kind] = max(self.peak_by_kind.get(kind, 0), size)

    def sample(self, final_pid=None) -> None:
        footprint = resident = 0
        for pid in tree(self.pid):
            usage = usage_of(pid)
            if usage is None:
                continue
            record = self.per_pid.setdefault(pid, {})
            for key, value in usage.items():
                record[key] = max(record.get(key, 0), value)
            footprint += usage["footprint"]
            resident += usage["resident"]
        self.peak_tree_footprint = max(self.peak_tree_footprint, footprint)
        self.peak_tree_resident = max(self.peak_tree_resident, resident)
        if self.memory_line is not None:
            highest = max([footprint] + [r.get("lifetime_footprint", 0) for r in self.per_pid.values()])
            if highest > self.memory_line:
                self.passed_line = True
                for pid in tree(self.pid):
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except OSError:  # it has already ended
                        pass
        self.samples += 1
        self.sample_folders()

    def _run(self) -> None:
        while not self._done.wait(self.interval):
            self.sample()

    def stop(self) -> dict:
        self._done.set()
        self._thread.join()
        self.sample()  # the end (for an exited, unreaped child: its final counters)
        return self.result()

    def result(self) -> dict:
        measured = bool(self.per_pid)
        unmeasured = list(ALWAYS_UNMEASURED) + ([] if measured else [NOT_ELSEWHERE])

        def total(key):
            return sum(r.get(key, 0) for r in self.per_pid.values()) if measured else None

        lifetime = max((r.get("lifetime_footprint", 0) for r in self.per_pid.values()), default=0)
        return {"samples": self.samples, "processes": len(self.per_pid), "timed_out": self.timed_out,
                "stopped_at_memory_line": self.passed_line,
                "peak_footprint_bytes": max(self.peak_tree_footprint, lifetime) if measured else None,
                "peak_resident_bytes": self.peak_tree_resident if measured else None,
                "cpu_seconds": total("cpu_seconds"), "read_bytes": total("read_bytes"),
                "written_bytes_device": total("written_bytes"),
                "written_bytes_logical": total("logical_written_bytes"),
                "peak_disk_bytes": self.peak_disk, "peak_scratch_bytes": self.peak_scratch,
                "peak_disk_by_kind": self.peak_by_kind, "unmeasured": unmeasured}


def run_sampled(argv, out_dir: Path, folders=(), timeout_s: float = 540, env=None, interval: float = 0.05,
                memory_line: int = None) -> dict:
    """Run one child to its end under the sampler. Its output goes to new files in `out_dir`. `memory_line`: see
    `Sampler`; the footprint is measured on macOS only, so elsewhere no line is enforced."""
    env = mb.clean_env() if env is None else env
    with tempfile.NamedTemporaryFile(dir=str(out_dir), suffix=".out", delete=False) as out, \
            tempfile.NamedTemporaryFile(dir=str(out_dir), suffix=".err", delete=False) as err:
        started = time.monotonic()
        process = subprocess.Popen([str(a) for a in argv], stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                   env=env, pass_fds=tuple(common.held_lock))
        sampler = Sampler(process.pid, folders, interval, memory_line).start()

        def too_long():
            sampler.timed_out = True
            process.kill()

        timer = threading.Timer(timeout_s, too_long)
        timer.daemon = True
        timer.start()
        try:
            if not mb.wait_for_exit(process.pid):  # no kqueue here: reap first, there are no final counters
                process.wait()
            elapsed = time.monotonic() - started
            costs = sampler.stop()  # on macOS the child is not reaped yet, so its final counters are read
            process.wait()
        finally:
            timer.cancel()
            if process.returncode is None:  # the driver is being ended: its child is ended first
                for pid in reversed(tree(process.pid)):
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except OSError:
                        pass
                process.wait()
        out_path, err_path = Path(out.name), Path(err.name)
    costs.update({"seconds": elapsed, "returncode": process.returncode,
                  "stdout": out_path.read_text(encoding="utf-8", errors="replace"),
                  "stderr": err_path.read_text(encoding="utf-8", errors="replace")})
    return costs
