#!/usr/bin/env python3
"""The consumer application's shape (S7-T4 ruling 9, LC-02): slices of new small files handed one after another to an
index that starts empty. One process, one run; the harness (`measured_baseline.py --cells 'slices/*'`) starts it as a
child, with a time limit, once per run.

    slices_shape.py MODE --work DIR --slices N --files M [--library PATH] [--keep-generations N]

MODE `library-kept`, `library-reopened` (the engine through `ss_apply_changes` of the shipped library: a handle opened
after the first slice is kept open through the later writes, or closed before each write and opened, asked a status and a
query, and closed again after it), or `fts5` (the comparator's `apply_changes`: one connection kept open, one
transaction and one checkpoint per slice).

The files are generated as `tests/test_library_memory.py` generates them (random 1 to 3 KB texts of invented words,
`random.Random(11)`, a slice's request built before its clock starts, so both engines get the same bytes). Per slice:
wall time of the write, bytes written (the files the write created or changed in the index directory, and the process's
own storage-write counter), the index directory's bytes, and the process's physical footprint and its lifetime
high-water mark (macOS `proc_pid_rusage`, as the memory test reads them). The last line of standard output is one JSON
document. All content is invented.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import json
import os
import random
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SYLLABLES = ["ka", "lo", "mi", "ra", "tu", "ve", "so", "ni", "pa", "du", "be", "zo", "fi", "gra", "plu", "sten", "dor",
             "quil", "wam", "hex"]


class Source:
    """The same files for every mode: one generator, seeded."""

    def __init__(self):
        self.rng = random.Random(11)
        self.vocabulary = ["".join(self.rng.choice(SYLLABLES) for _ in range(self.rng.randint(2, 4))) for _ in range(40000)]

    def text(self, size: int) -> bytes:
        out, total = [], 0
        while total < size:
            word = self.rng.choice(self.vocabulary) + str(self.rng.randint(0, 99999))
            out.append(word)
            total += len(word) + 1
        return " ".join(out).encode()[:size]

    def request(self, number: int, files: int, first: bool) -> dict:
        changes = [{"op": "add", "root_id": "r1", "path": "dir%d/f%d_%d.md" % (number, number, i),
                    "content_base64": base64.b64encode(self.text(self.rng.randint(1000, 3000))).decode()}
                   for i in range(files)]
        request = {"changes": changes}
        if first:
            request["roots"] = [{"root_id": "r1", "label": "r1", "kind": "host"}]
        return request


def footprint():
    """(physical footprint, lifetime high-water footprint, storage bytes written) of this process, or None."""
    if sys.platform != "darwin":
        return None
    libproc = ctypes.CDLL("/usr/lib/libproc.dylib")
    buffer = ctypes.create_string_buffer(512)
    if libproc.proc_pid_rusage(os.getpid(), 4, buffer) != 0:
        return None
    fields = struct.unpack_from("16x35Q", buffer)  # rusage_info_v4: a 16-byte uuid, then 64-bit fields
    return fields[7], fields[28], fields[17]  # ri_phys_footprint, ri_lifetime_max_phys_footprint, ri_diskio_byteswritten


FOOTPRINT_LIMIT = 2 * 1024 ** 3  # the 2 GB rule (S7-T4 ruling 31): a run whose footprint passes this is stopped


def listing(path: Path) -> dict:
    out = {}
    for directory, _dirs, names in os.walk(str(path)):
        for name in names:
            full = os.path.join(directory, name)
            st = os.lstat(full)
            out[os.path.relpath(full, str(path))] = (st.st_size, st.st_mtime_ns)
    return out


def changed_bytes(before: dict, after: dict) -> int:
    return sum(v[0] for k, v in after.items() if before.get(k) != v)


class Library:
    def __init__(self, path: str):
        lib = ctypes.CDLL(path)
        lib.ss_apply_changes.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
        lib.ss_apply_changes.restype = ctypes.c_void_p
        lib.ss_free.argtypes = [ctypes.c_void_p]
        lib.ss_free.restype = None
        lib.ss_last_error.restype = ctypes.c_char_p
        lib.ss_open.argtypes = [ctypes.c_char_p]
        lib.ss_open.restype = ctypes.c_void_p
        lib.ss_close.argtypes = [ctypes.c_void_p]
        lib.ss_close.restype = None
        lib.ss_status.argtypes = [ctypes.c_void_p]
        lib.ss_status.restype = ctypes.c_void_p
        lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t,
                                 ctypes.c_char_p]
        lib.ss_query.restype = ctypes.c_void_p
        self.lib = lib

    def apply(self, index: str, request: bytes, options: bytes | None = None) -> None:
        result = self.lib.ss_apply_changes(index.encode(), request, options)
        if not result:
            raise SystemExit("ss_apply_changes failed: " + self.lib.ss_last_error().decode())
        self.lib.ss_free(result)

    def open(self, index: str):
        handle = self.lib.ss_open(index.encode())
        if not handle:
            raise SystemExit("ss_open failed: " + self.lib.ss_last_error().decode())
        return handle

    def ask(self, handle) -> None:
        for answer in (self.lib.ss_status(handle), self.lib.ss_query(handle, b"kalo", None, 0, 5,
                                                                    b'{"retrieval_mode":"lexical"}')):
            if not answer:
                raise SystemExit("a read failed: " + self.lib.ss_last_error().decode())
            self.lib.ss_free(answer)

    def close(self, handle) -> None:
        self.lib.ss_close(handle)


def run(mode: str, work: Path, slices: int, files: int, library: str | None, keep_generations: int | None = None) -> dict:
    options = json.dumps({"keep_generations": keep_generations}).encode() if keep_generations else None
    source = Source()
    index = work / "index"
    lib = Library(library) if mode.startswith("library") else None
    conn = None
    comparator = None
    if mode == "fts5":
        import fts5_comparator as comparator
        index.mkdir(parents=True)
        conn = comparator.sqlite3.connect(str(comparator.db_path(index)), isolation_level=None)
        comparator.tune(conn, "full")
        comparator.create(conn, "unicode61", "full")
        conn.execute("INSERT INTO meta VALUES(?, ?)", (comparator.COMPLETE_KEY, "1"))  # an empty index is the start, not a build
    handle = None
    out = []
    stopped = False
    for number in range(slices):
        request = source.request(number, files, first=number == 0)
        payload = json.dumps(request).encode()
        before = listing(index) if index.exists() else {}
        counters_before = footprint()
        extra = 0.0
        if lib is not None:
            if mode == "library-reopened" and handle is not None:
                lib.close(handle)
                handle = None
            started = time.perf_counter_ns()
            lib.apply(str(index), payload, options)
            elapsed = time.perf_counter_ns() - started
            if mode == "library-kept" and handle is None:
                handle = lib.open(str(index))
            if mode == "library-reopened":
                started = time.perf_counter_ns()
                handle = lib.open(str(index))
                lib.ask(handle)
                lib.close(handle)
                handle = None
                extra = (time.perf_counter_ns() - started) / 1e6
        else:
            started = time.perf_counter_ns()
            # the same span as the library's: the request's JSON is parsed inside the clock (S7-T4 ruling 45)
            comparator.apply_changes(conn, json.loads(payload), comparator.Clocks())
            elapsed = time.perf_counter_ns() - started
        after = listing(index)
        counters = footprint()
        row = {"slice": number + 1, "files": files, "wall_ms": elapsed / 1e6, "after_write_open_ask_close_ms": extra,
               "index_dir_changed_bytes": changed_bytes(before, after),
               "index_dir_bytes": sum(v[0] for v in after.values()), "index_dir_files": len(after)}
        if counters is not None and counters_before is not None:
            row.update({"storage_written_bytes": counters[2] - counters_before[2], "footprint_bytes": counters[0],
                        "peak_footprint_bytes": counters[1]})
        out.append(row)
        if row.get("peak_footprint_bytes", 0) > FOOTPRINT_LIMIT:
            stopped = True  # the run stops here and says which slice it reached
            break
    if handle is not None:
        lib.close(handle)
    if conn is not None:
        comparator.close_index(conn, index)
    return {"mode": mode, "slices": out, "stopped_over_2gb": stopped}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("mode", choices=("library-kept", "library-reopened", "fts5"))
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--slices", type=int, required=True)
    parser.add_argument("--files", type=int, required=True)
    parser.add_argument("--library", default=None)
    parser.add_argument("--keep-generations", type=int, default=None,
                        help="the library's `keep_generations` option (absent: every generation is kept, the library's default)")
    args = parser.parse_args(argv)
    if args.mode.startswith("library") and not args.library:
        parser.error("the library modes need --library")
    args.work.mkdir(parents=True, exist_ok=True)
    print(json.dumps(run(args.mode, args.work, args.slices, args.files, args.library, args.keep_generations)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
