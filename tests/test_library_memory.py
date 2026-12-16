"""S6-T33: a process that calls the library's write entry points again and again does not grow.

Before S6-T33 every call left the memory it had used in the C allocator (on
macOS `malloc` keeps freed large blocks resident): eight different files of
1 MiB each, one call each, grew a Python process by about 407 MiB, and the growth had no level. Now a write's working memory comes from
an arena over `std.heap.page_allocator` that is destroyed when the call
returns, and the same eight calls leave the process about 10 MiB above where
it was after the first one (10.5 to 10.6 MiB in 20 runs).

The test starts a child Python process (so the parent's own size is not in the
figure), loads the library with `ctypes`, applies one small file (to create the
index and settle the process), reads the resident size (`ps -o rss=`), applies
eight different files of 1 MiB each (random words of 4 to 9 letters) and reads
the resident size again. It asserts the growth over those eight calls is under
BOUND_MIB.

BOUND_MIB = 64. Figures (macOS arm64, ReleaseFast library, 20 runs of the
head, and the library of `main` before this task, 3 runs): see the S6-T33 task
file; the head's growth is at most HEAD_MAX_MIB, `main`'s was MAIN_MIB, so the
bound is more than twice the first and far below the second.

macOS only, as `test_query_latency.py` is: the library is the shipped macOS
arm64 one (or SEARCH_SIMPLI_LIBRARY_PATH), and the figures are macOS
`malloc`'s; Linux's glibc was not measured, so no Linux figure is asserted.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
BOUND_MIB = 64
HEAD_MAX_MIB = 10.6  # 20 runs of the head's library: 10.5 to 10.6
MAIN_MIB = 407.1  # 3 runs of main's library: 407.0 to 407.1
# `ss_index_folder`, one call on a folder of 10,000 files (20,002 documents):
FAILED_BOUND_MIB = 16
FAILED_HEAD_MIB = 6.1  # growth over eight failed writes, head's library; a plant that frees the arena only on success: 25
INDEX_BOUND_MIB = 32
INDEX_HEAD_MIB = 1.7  # growth over the call, head's library: 1.6 to 1.7 in 20 runs
INDEX_MAIN_MIB = 151.0  # main's library (resident 168.2 after, 17.2 before)
# `ss_import_json`, one payload of 5,000 documents (about 20 MB of JSON):
IMPORT_BOUND_MIB = 24
IMPORT_HEAD_MIB = 0.5  # 0.5 in 20 runs
IMPORT_MAIN_MIB = 92.8
# `searchd serve --allow-write`: resident size after eight different 1 MiB writes:
SERVER_BOUND_MIB = 200
SERVER_HEAD_MIB = 94.1  # resident after the eighth write, head's ReleaseFast searchd: 86.0 to 94.1 in 20 runs
SERVER_MAIN_MIB = 863.1  # main's

# S6-T34: the peak of one write. A host that applies a folder in slices of 2,000 small files
# (the consumer app's shape) is judged by the peak of each call, not only by what it keeps.
# The test builds an index of SLICE_PRE_FILES files in slices, then makes one more slice of
# 2,000 and reads the process's own high-water mark of its physical footprint (macOS
# `proc_pid_rusage`, `ri_lifetime_max_phys_footprint`: the figure the system itself keeps, which
# unlike the resident size does not read low when pages have been swapped out).
# SLICE_BOUND_MIB is S6-T34 ruling 4 scaled to this size: under 300 MiB at the twelfth slice
# (22,000 files already indexed) and less than 10 MiB more for each further slice, so
# 300 - 10 * (12 - 5) = 230 MiB at the fifth slice (8,000 files already indexed).
# The figure is SLICE_HEAD_MIB (the whole child process, about 50 MiB of which is its own once the
# library keeps nothing); `main`'s library gave SLICE_MAIN_MIB, so the test fails on it.
SLICE_PRE_FILES = 8000
SLICE_BOUND_MIB = 230
SLICE_HEAD_MIB = 183.8  # 5 runs of the head's library: 183.8 to 183.9 (footprint 50.4 before the slice, 50.4 after it)
SLICE_MAIN_MIB = 410.0  # 5 runs of main's library: 409.9 to 410.1 (footprint 111.2 before the slice, 126.0 after it)

# S6-T37: the rise of one write over the level before it, at the twelfth slice. The first eleven
# slices (22,000 files) are built with the same generator, the twelfth is measured: the child's
# highest footprint after it, less its footprint before the call (the request already built, so the
# host's copy of the slice is in both). The rise grows with the index (S6-T37: about 9 MiB per
# 1,000 files already indexed on `main`): a write that read the previous generation's four section
# files whole held them with the new generation; since S6-T37 it maps them (`apply.zig`,
# `mapOrRead`) and the merge gives its parts back as it copies them.
# S6-T38 (rulings 9 to 11, 19): since S6-T38 the new generation's large sections are written to
# unlinked scratch files in the index folder and mapped for the publish (`write_scratch.zig`), so
# they are not held in memory with the previous generation's mapped sections. The figure is the
# kernel's own: `ri_lifetime_max_phys_footprint` of the child (the twelfth call is the highest of
# the twelve, so it is that call's peak; read after the call, less the footprint before it). The
# kernel's per-call interval maximum (`RLIMIT_FOOTPRINT_INTERVAL`) gave 91.0 MiB for the same call in
# the S6-T38 measurements, 0.3 MiB over this test's reading (the footprint before the call differs
# by the request already built); the lifetime figure is kept because it needs no reset call. The
# bound is the head's rise times 1.16, the margin the bound of S6-T37 had (180 over 155.1).
SLICE_RISE_PRE_FILES = 22000
SLICE_RISE_BOUND_MIB = 106
SLICE_RISE_HEAD_MIB = 90.7  # 2 runs of the head's library: 90.6, 90.7 (footprint 51.1 before the call, 141.7 and 141.8 at the peak)
SLICE_RISE_MAIN_MIB = 155.1  # 2 runs of main's library: 155.1, 155.1 (footprint 51.1 and 51.0 before the call); the S6-T37 bound of 180 no longer holds the head
SLICE_RISE_BEFORE_S6T38_MIB = 239.8  # S6-T36's library (S6-T37's figure before its change)

# S6-T34 ruling 11: a handle opened after each write and closed again gives its memory back.
# Eight slices of 2,000 files with an open, a status, a query and a close after each: the
# footprint after the eighth slice less the footprint after the first.
HANDLE_BOUND_MIB = 64
HANDLE_HEAD_MIB = 13.2  # 5 runs of the head's library: 13.0 to 13.2 (footprint 38.8 after the first slice, 52.0 after the eighth)
HANDLE_MAIN_MIB = 865.8  # 2 runs of main's library: 865.8 (79.6 after the first slice, 945.4 after the eighth)

# S6-T36: the peak of one fresh build (`ss_apply_changes` on an empty index, one call). The library
# refuses more than 10,000 changes in a call, so the largest shape one call can carry is 10,000
# small files (1 to 3 KB, about 19 MiB of text). The figure is the highest footprint sample (5 ms)
# during the call less the footprint before it, so the host's own copy of the request is not in it.
# Each bound is halfway between the head's figure and `main`'s (macOS arm64, ReleaseFast, the
# machine's load 3 to 5, the head's worst run against `main`'s best: see the S6-T36 task file).
FRESH_FILES = 10000
FRESH_BOUND_MIB = 318
FRESH_HEAD_MIB = 253.3  # 5 runs of the head's library: 240.8 to 253.3 (52.7 MiB before the call; 19.1 MiB of text)
FRESH_MAIN_MIB = 383.8  # 4 runs of main's library: 383.8 to 391.8
ONE_FILE_BYTES = 10 * 1024 * 1024 - 1024
# S6-T49 moved the one-line bound from 168 to 120 (0.13.11: the chunk loop's scratch arenas are freed
# after the loop, `rank` and `fill` after the placement loop, the dictionary map is made once).
ONE_FILE_BOUND_MIB = 120
# Figures of the committed library (S6-T49, Validation 1): the head's ten runs 102.3 to 113.2, main's three 128.3 to 147.8.
ONE_FILE_HEAD_MIB = 113.2  # one line; the worst of ten runs of the head's library (84 MiB before the call)
ONE_FILE_MAIN_MIB = 128.3  # the best of three runs of 0.13.10's library (main)
ONE_FILE_LINES_BOUND_MIB = 158
ONE_FILE_LINES_HEAD_MIB = 131.0  # lines of about 77 bytes; 5 runs of the head's library: 120.2 to 131.0
ONE_FILE_LINES_MAIN_MIB = 184.3  # 4 runs of main's library: 184.3 to 203.1

# S6-T35: what an open handle holds, on two corpora of HOLD_FILES small text files (1 to 3 KB), each
# built in slices of 2,000, then one `ss_open`: the footprint after it less the footprint before
# it. The documents and lexical section files are mapped (not read into memory), so the handle
# holds the decoded dictionary and lists and little else.
# (1) Invented words with a number, so almost every term is new: the corpus that holds the most.
#     HOLD_HEAD_MIB is the head's figure (211.5 in each of five runs; footprint 51.1 before the open, 262.6 after it);
#     `main`'s library holds HOLD_MAIN_MIB (299.3, one run). HOLD_BOUND_MIB is 250, 1.18 times the
#     head's figure and 49 MiB under `main`'s. (The aim of 120 MiB belongs to a change that keeps
#     the dictionary encoded, a task of its own: S6-T35 ruling 18.)
# (2) Words drawn Zipf-weighted from 30,000 invented words with no number, as in text: the corpus
#     of ordinary prose. ZIPF_HEAD_MIB is the head's figure (29.5 in each of five runs; footprint 75.4 before
#     the open); `main`'s library holds ZIPF_MAIN_MIB (91.1, one run).
#     ZIPF_BOUND_MIB is at least 1.5 times the head's figure and under `main`'s.
HOLD_FILES = 24000
HOLD_BOUND_MIB = 250
HOLD_HEAD_MIB = 211.5
HOLD_MAIN_MIB = 299.3
ZIPF_BOUND_MIB = 50
ZIPF_HEAD_MIB = 29.5
ZIPF_MAIN_MIB = 91.1

PRELUDE = r"""
import base64, ctypes, json, os, random, subprocess, sys, tempfile
lib = ctypes.CDLL(sys.argv[1])
lib.ss_apply_changes.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
lib.ss_apply_changes.restype = ctypes.c_void_p
lib.ss_index_folder.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
lib.ss_index_folder.restype = ctypes.c_void_p
lib.ss_import_json.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
lib.ss_import_json.restype = ctypes.c_int64
lib.ss_free.argtypes = [ctypes.c_void_p]
lib.ss_free.restype = None
lib.ss_last_error.restype = ctypes.c_char_p

def rss_mib():
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True, timeout=30).stdout
    return int(out.strip()) / 1024

def words(rng, size):
    letters = "abcdefghijklmnopqrstuvwxyz"
    out, total = [], 0
    while total < size:
        word = "".join(rng.choice(letters) for _ in range(rng.randint(4, 9)))
        out.append(word)
        total += len(word) + 1
    return " ".join(out).encode()[:size]
"""

APPLY_CHILD = PRELUDE + r"""
def apply(index, path, content, roots):
    request = {"changes": [{"op": "add", "root_id": "r1", "path": path, "content_base64": base64.b64encode(content).decode()}]}
    if roots:
        request["roots"] = [{"root_id": "r1", "label": "r1", "kind": "host"}]
    result = lib.ss_apply_changes(index.encode(), json.dumps(request).encode(), None)
    if not result:
        raise SystemExit("ss_apply_changes failed: " + lib.ss_last_error().decode())
    lib.ss_free(result)

with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    rng = random.Random(7)
    apply(index, "first.md", b"harbours and lanterns\n", True)
    before = rss_mib()
    for i in range(8):
        apply(index, "file%d.md" % i, words(rng, 1048575), False)
    after = rss_mib()
print(json.dumps({"before_mib": before, "after_mib": after}))
"""

# Eight FAILED writes: each batch holds one valid 1 MiB file and then a change
# with an undeclared root, so the request is parsed and the batch is refused
# after the large content is in the write's arena. Each call must return null.
FAILED_CHILD = PRELUDE + r"""
def refused(index, i, rng):
    changes = [
        {"op": "add", "root_id": "r1", "path": "file%d.md" % i, "content_base64": base64.b64encode(words(rng, 1048575)).decode()},
        {"op": "add", "root_id": "nosuch", "path": "x.md", "content_base64": "eA=="},
    ]
    result = lib.ss_apply_changes(index.encode(), json.dumps({"changes": changes}).encode(), None)
    if result:
        raise SystemExit("a refused batch was applied")
    if b"undeclared root" not in lib.ss_last_error():
        raise SystemExit("not the refusal this test makes: " + lib.ss_last_error().decode())

with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    seed = {"roots": [{"root_id": "r1", "label": "r1", "kind": "host"}], "changes": [{"op": "add", "root_id": "r1", "path": "first.md", "content_base64": base64.b64encode(b"harbours and lanterns\n").decode()}]}
    lib.ss_free(lib.ss_apply_changes(index.encode(), json.dumps(seed).encode(), None))
    rng = random.Random(7)
    before = rss_mib()
    for i in range(8):
        refused(index, i, rng)
    after = rss_mib()
print(json.dumps({"before_mib": before, "after_mib": after}))
"""

# One `ss_index_folder` call on the folder named in argv[2].
INDEX_CHILD = PRELUDE + r"""
with tempfile.TemporaryDirectory() as tmp:
    before = rss_mib()
    report = lib.ss_index_folder(os.path.join(tmp, "out").encode(), sys.argv[2].encode(), b"")
    if not report:
        raise SystemExit("ss_index_folder failed: " + lib.ss_last_error().decode())
    lib.ss_free(report)
    after = rss_mib()
print(json.dumps({"before_mib": before, "after_mib": after}))
"""

# One `ss_import_json` call on a payload of 5,000 documents built here and kept
# alive across the call, so its own size is in both figures.
IMPORT_CHILD = PRELUDE + r"""
rng = random.Random(5)
syllables = ["ka", "lo", "mi", "ra", "tu", "ve", "so", "ni", "pa", "du", "be", "zo", "fi", "gra", "plu", "sten", "dor", "quil", "wam", "hex"]
vocabulary = ["".join(rng.choice(syllables) for _ in range(rng.randint(2, 4))) + str(i % 9973) for i in range(30000)]
documents = []
for i in range(5000):
    text = " ".join(rng.choice(vocabulary) for _ in range(rng.randint(250, 400)))
    documents.append({"id": "d%d" % i, "path": "inv/f%d.md" % i, "start_line": 1, "end_line": 1, "text": text, "vector": [], "required_labels": []})
payload = json.dumps({"format_version": 1, "generation": 1, "analyzer_id": "ascii-alnum-v1", "embedding_model_id": "none", "documents": documents}).encode()
del documents
with tempfile.TemporaryDirectory() as tmp:
    before = rss_mib()
    generation = lib.ss_import_json(os.path.join(tmp, "out").encode(), payload, len(payload))
    if generation < 1:
        raise SystemExit("ss_import_json failed: %d %s" % (generation, lib.ss_last_error().decode()))
    after = rss_mib()
print(json.dumps({"before_mib": before, "after_mib": after, "payload_mib": len(payload) / 1048576}))
"""

# One slice of 2,000 new files of 1 to 3 KB (invented words, different in every slice) onto an
# index that already holds SLICE_PRE_FILES files made the same way; reports the process's
# footprint before the slice and its lifetime high-water mark after it.
SLICE_HELPERS = PRELUDE + r"""
import struct
libproc = ctypes.CDLL("/usr/lib/libproc.dylib")
def footprint_mib():
    buffer = ctypes.create_string_buffer(512)
    if libproc.proc_pid_rusage(os.getpid(), 4, buffer) != 0:
        raise SystemExit("proc_pid_rusage failed")
    fields = struct.unpack_from("16x35Q", buffer)  # rusage_info_v4: a 16-byte uuid, then 64-bit fields
    return fields[7] / 1048576, fields[28] / 1048576  # ri_phys_footprint, ri_lifetime_max_phys_footprint

rng = random.Random(11)
syllables = ["ka", "lo", "mi", "ra", "tu", "ve", "so", "ni", "pa", "du", "be", "zo", "fi", "gra", "plu", "sten", "dor", "quil", "wam", "hex"]
vocabulary = ["".join(rng.choice(syllables) for _ in range(rng.randint(2, 4))) for _ in range(40000)]

def text(size):
    out, total = [], 0
    while total < size:
        word = rng.choice(vocabulary) + str(rng.randint(0, 99999))
        out.append(word)
        total += len(word) + 1
    return " ".join(out).encode()[:size]

def slice_request(number, first=False):
    changes = [{"op": "add", "root_id": "r1", "path": "dir%d/f%d_%d.md" % (number, number, i), "content_base64": base64.b64encode(text(rng.randint(1000, 3000))).decode()} for i in range(2000)]
    request = {"changes": changes}
    if first:
        request["roots"] = [{"root_id": "r1", "label": "r1", "kind": "host"}]
    return json.dumps(request).encode()

def apply(index, request):
    result = lib.ss_apply_changes(index.encode(), request, None)
    if not result:
        raise SystemExit("ss_apply_changes failed: " + lib.ss_last_error().decode())
    lib.ss_free(result)

"""

SLICE_CHILD = SLICE_HELPERS + r"""
with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    for number in range(int(sys.argv[2]) // 2000):
        apply(index, slice_request(number, first=number == 0))
    request = slice_request(int(sys.argv[2]) // 2000)
    before, _ = footprint_mib()
    apply(index, request)
    after, peak = footprint_mib()
print(json.dumps({"before_mib": before, "after_mib": after, "peak_mib": peak}))
"""

# S6-T34: eight slices of 2,000 new files, and after each one a handle opened on the new generation,
# asked a status and a query, and closed (what a host does between writes). Reports the footprint
# after the first slice and after the eighth: the difference is what the open and close leave behind.
HANDLE_CHILD = SLICE_HELPERS + r"""
lib.ss_open.argtypes = [ctypes.c_char_p]
lib.ss_open.restype = ctypes.c_void_p
lib.ss_close.argtypes = [ctypes.c_void_p]
lib.ss_close.restype = None
lib.ss_status.argtypes = [ctypes.c_void_p]
lib.ss_status.restype = ctypes.c_void_p
lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
lib.ss_query.restype = ctypes.c_void_p

def open_ask_close(index):
    handle = lib.ss_open(index.encode())
    if not handle:
        raise SystemExit("ss_open failed: " + lib.ss_last_error().decode())
    for answer in (lib.ss_status(handle), lib.ss_query(handle, b"kalo", None, 0, 5, b'{"retrieval_mode":"lexical"}')):
        if not answer:
            raise SystemExit("a read failed: " + lib.ss_last_error().decode())
        lib.ss_free(answer)
    lib.ss_close(handle)

with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    sizes = []
    for number in range(8):
        apply(index, slice_request(number, first=number == 0))
        open_ask_close(index)
        sizes.append(footprint_mib()[0])
print(json.dumps({"before_mib": sizes[0], "after_mib": sizes[-1], "peak_mib": footprint_mib()[1]}))
"""

# S6-T35: an index of argv[2] files in slices of 2,000 (argv[3] "zipf": words drawn Zipf-weighted from
# 30,000 invented words, with no number), then one ss_open; the footprint before and after it.
HOLD_CHILD = SLICE_HELPERS + r"""
import itertools
lib.ss_open.argtypes = [ctypes.c_char_p]
lib.ss_open.restype = ctypes.c_void_p
lib.ss_close.argtypes = [ctypes.c_void_p]
lib.ss_close.restype = None

if len(sys.argv) > 3 and sys.argv[3] == "zipf":
    zipf_words = ["".join(rng.choice(syllables) for _ in range(rng.randint(2, 5))) for _ in range(30000)]
    cumulative = list(itertools.accumulate(1.0 / (rank + 1) ** 1.05 for rank in range(30000)))

    def text(size):
        out, total = [], 0
        while total < size:
            word = rng.choices(zipf_words, cum_weights=cumulative)[0]
            out.append(word)
            total += len(word) + 1
        return " ".join(out).encode()[:size]

with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    for number in range(int(sys.argv[2]) // 2000):
        apply(index, slice_request(number, first=number == 0))
    before, _ = footprint_mib()
    handle = lib.ss_open(index.encode())
    if not handle:
        raise SystemExit("ss_open failed: " + lib.ss_last_error().decode())
    after, peak = footprint_mib()
    lib.ss_close(handle)
print(json.dumps({"before_mib": before, "after_mib": after, "peak_mib": peak}))
"""

# `searchd serve|mcp <index> --allow-write` (argv[2]): eight different 1 MiB
# writes, one request each.
SERVER_CHILD = r"""
import base64, json, os, random, subprocess, sys, tempfile
binary = sys.argv[1]
def words(rng, size):
    letters = "abcdefghijklmnopqrstuvwxyz"
    out, total = [], 0
    while total < size:
        word = "".join(rng.choice(letters) for _ in range(rng.randint(4, 9)))
        out.append(word)
        total += len(word) + 1
    return " ".join(out).encode()[:size]
def rss_mib(pid):
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True, timeout=30).stdout
    return int(out.strip()) / 1024
with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    seed = os.path.join(tmp, "seed.json")
    request = {"roots": [{"root_id": "r1", "label": "r1", "kind": "host"}], "changes": [{"op": "add", "root_id": "r1", "path": "first.md", "content_base64": base64.b64encode(b"harbours and lanterns\n").decode()}]}
    with open(seed, "w") as handle:
        json.dump(request, handle)
    made = subprocess.run([binary, "apply", index, "--changes", seed], capture_output=True, text=True, timeout=120)
    if made.returncode != 0:
        raise SystemExit("searchd apply failed: " + made.stderr)
    mode = sys.argv[2]
    server = subprocess.Popen([binary, mode, index, "--allow-write"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        def send(message):
            server.stdin.write((json.dumps(message) + "\n").encode())
            server.stdin.flush()
        def ask(identifier, method, params):
            if mode == "mcp" and method != "initialize":
                method, params = "tools/call", {"name": method, "arguments": params}
            send({"jsonrpc": "2.0", "id": identifier, "method": method, "params": params})
            answer = json.loads(server.stdout.readline())
            if "result" not in answer or answer["result"].get("isError"):
                raise SystemExit("request failed: " + json.dumps(answer)[:300])
            return answer
        if mode == "mcp":
            ask(100, "initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "memory-test", "version": "1"}})
            send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        ask(0, "search_knowledge", {"query": "harbours", "retrieval_mode": "lexical", "top_k": 3})
        before = rss_mib(server.pid)
        rng = random.Random(7)
        for i in range(8):
            change = {"op": "add", "root_id": "r1", "path": "file%d.md" % i, "content_base64": base64.b64encode(words(rng, 1048575)).decode()}
            ask(i + 1, "apply_changes", {"changes": [change]})
        after = rss_mib(server.pid)
        server.stdin.close()
        server.wait(timeout=60)
    finally:
        if server.poll() is None:
            server.kill()
            server.wait(timeout=30)
print(json.dumps({"before_mib": before, "after_mib": after}))
"""

# S6-T36: one fresh build, as above. argv[2] files of 1 to 3 KB, or (argv[3] bytes, not 0) one file of that
# size: a single line, or with a line break in place of every seventh space (argv[4] "lines").
FRESH_CHILD = SLICE_HELPERS + r"""
import threading, time
count, size, shape = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
if size:
    body = text(size)
    if shape == "lines":
        words = body.split(b" ")
        body = b"".join(word + (b"\n" if (k + 1) % 7 == 0 else b" ") for k, word in enumerate(words)).rstrip()
    request = json.dumps({"roots": [{"root_id": "r1", "label": "r1", "kind": "host"}], "changes": [{"op": "add", "root_id": "r1", "path": "one.md", "content_base64": base64.b64encode(body).decode()}]}).encode()
    text_bytes = len(body)
    del body
else:
    changes, text_bytes = [], 0
    for number in range(count):
        content = text(rng.randint(1000, 3000))
        text_bytes += len(content)
        changes.append({"op": "add", "root_id": "r1", "path": "dir%d/f%d.md" % (number // 1000, number), "content_base64": base64.b64encode(content).decode()})
    request = json.dumps({"roots": [{"root_id": "r1", "label": "r1", "kind": "host"}], "changes": changes}).encode()
    del changes
with tempfile.TemporaryDirectory() as tmp:
    index = os.path.join(tmp, "index")
    before, _ = footprint_mib()
    peak, stop = [before], [False]
    def sample():
        while not stop[0]:
            peak[0] = max(peak[0], footprint_mib()[0])
            time.sleep(0.005)
    sampler = threading.Thread(target=sample, daemon=True)
    sampler.start()
    apply(index, request)
    stop[0] = True
    sampler.join()
    after, _ = footprint_mib()
print(json.dumps({"before_mib": before, "after_mib": after, "peak_mib": peak[0], "text_mib": text_bytes / 1048576, "during_call_mib": peak[0] - before}))
"""


def library_path():
    override = os.environ.get("SEARCH_SIMPLI_LIBRARY_PATH")
    if override:
        return override
    if platform.system() == "Darwin" and platform.machine() == "arm64" and SHIPPED.exists():
        return str(SHIPPED)
    return None


def run_child(code, *args, timeout=300):
    done = subprocess.run([sys.executable, "-I", "-c", code, *args], capture_output=True, text=True, timeout=timeout)
    if done.returncode != 0:
        raise AssertionError(done.stderr or done.stdout)
    figures = json.loads(done.stdout.strip().splitlines()[-1])
    growth = figures["after_mib"] - figures["before_mib"]
    print("\n" + json.dumps({k: round(v, 1) for k, v in figures.items()} | {"growth_mib": round(growth, 1)}))
    return figures, growth


@unittest.skipUnless(library_path(), "needs the shipped macOS arm64 library")
class LibraryMemoryTest(unittest.TestCase):
    def test_eight_different_files_of_1_mib_do_not_grow_the_process(self):
        figures, growth = run_child(APPLY_CHILD, library_path())
        self.assertLess(growth, BOUND_MIB, f"resident size grew {growth:.1f} MiB over eight 1 MiB writes: {figures}")

    def test_eight_failed_writes_of_1_mib_do_not_grow_the_process(self):
        figures, growth = run_child(FAILED_CHILD, library_path())
        self.assertLess(growth, FAILED_BOUND_MIB, f"resident size grew {growth:.1f} MiB over eight refused 1 MiB writes: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_one_slice_of_2000_files_onto_8000_peaks_under_the_scaled_bound(self):
        figures, _ = run_child(SLICE_CHILD, library_path(), str(SLICE_PRE_FILES), timeout=600)
        self.assertLess(figures["peak_mib"], SLICE_BOUND_MIB, f"peak footprint of one 2,000-file slice onto {SLICE_PRE_FILES} files: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_the_twelfth_slice_of_2000_files_onto_22000_rises_under_the_bound(self):
        figures, _ = run_child(SLICE_CHILD, library_path(), str(SLICE_RISE_PRE_FILES), timeout=600)
        rise = figures["peak_mib"] - figures["before_mib"]
        self.assertLess(rise, SLICE_RISE_BOUND_MIB, f"rise of the twelfth 2,000-file slice onto {SLICE_RISE_PRE_FILES} files: {rise:.1f} MiB: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_a_handle_opened_and_closed_after_each_of_eight_slices_leaves_the_process_where_it_was(self):
        figures, growth = run_child(HANDLE_CHILD, library_path(), timeout=600)
        self.assertLess(growth, HANDLE_BOUND_MIB, f"footprint grew {growth:.1f} MiB over seven opens and closes after 2,000-file slices: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_a_fresh_build_of_10000_small_files_peaks_under_the_bound(self):
        figures, _ = run_child(FRESH_CHILD, library_path(), str(FRESH_FILES), "0", "one_line", timeout=600)
        self.assertLess(figures["during_call_mib"], FRESH_BOUND_MIB, f"peak of one fresh build of {FRESH_FILES} files of 1 to 3 KB: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_a_fresh_build_of_one_file_just_under_10_mib_peaks_under_the_bound(self):
        figures, _ = run_child(FRESH_CHILD, library_path(), "1", str(ONE_FILE_BYTES), "one_line", timeout=600)
        self.assertLess(figures["during_call_mib"], ONE_FILE_BOUND_MIB, f"peak of one fresh build of one line of {ONE_FILE_BYTES} bytes: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_a_fresh_build_of_one_file_just_under_10_mib_with_line_breaks_peaks_under_the_bound(self):
        figures, _ = run_child(FRESH_CHILD, library_path(), "1", str(ONE_FILE_BYTES), "lines", timeout=600)
        self.assertLess(figures["during_call_mib"], ONE_FILE_LINES_BOUND_MIB, f"peak of one fresh build of {ONE_FILE_BYTES} bytes in lines of about 77: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_an_open_handle_on_24000_small_files_holds_under_the_bound(self):
        figures, growth = run_child(HOLD_CHILD, library_path(), str(HOLD_FILES), timeout=600)
        self.assertLess(growth, HOLD_BOUND_MIB, f"an open handle on {HOLD_FILES} files of invented words with numbers holds {growth:.1f} MiB: {figures}")

    @unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "the figure is macOS arm64's physical footprint")
    def test_an_open_handle_on_24000_files_of_text_like_words_holds_under_the_bound(self):
        figures, growth = run_child(HOLD_CHILD, library_path(), str(HOLD_FILES), "zipf", timeout=600)
        self.assertLess(growth, ZIPF_BOUND_MIB, f"an open handle on {HOLD_FILES} files of Zipf-weighted words holds {growth:.1f} MiB: {figures}")

    def test_indexing_a_folder_of_10000_files_leaves_the_process_where_it_was(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus = Path(tmp) / "corpus"
            subprocess.run(
                [sys.executable, "-I", str(ROOT / "scripts" / "gen_timing_corpus.py"), str(corpus), "10000", "240000"],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            figures, growth = run_child(INDEX_CHILD, library_path(), str(corpus))
        self.assertLess(growth, INDEX_BOUND_MIB, f"resident size grew {growth:.1f} MiB over one ss_index_folder call: {figures}")

    def test_importing_5000_documents_leaves_the_process_where_it_was(self):
        figures, growth = run_child(IMPORT_CHILD, library_path())
        self.assertLess(growth, IMPORT_BOUND_MIB, f"resident size grew {growth:.1f} MiB over one ss_import_json call: {figures}")


def release_searchd(scratch):
    """A ReleaseFast `searchd`: SEARCHD_RELEASE_BINARY, or built here with zig, or None."""
    override = os.environ.get("SEARCHD_RELEASE_BINARY")
    if override:
        return override
    if shutil.which("zig") is None:
        return None
    prefix = Path(scratch) / "prefix"
    built = subprocess.run(
        ["zig", "build", "-Doptimize=ReleaseFast", "--prefix", str(prefix)],
        cwd=ROOT / "zig",
        capture_output=True,
        text=True,
        timeout=600,
    )
    if built.returncode != 0:
        raise AssertionError("zig build failed:\n" + built.stderr)
    return str(prefix / "bin" / "searchd")


@unittest.skipUnless(
    platform.system() == "Darwin" and platform.machine() == "arm64" and shutil.which("zig") or os.environ.get("SEARCHD_RELEASE_BINARY"),
    "needs macOS arm64 and zig (or SEARCHD_RELEASE_BINARY): the figures are macOS malloc's, and a Debug build's allocator gives memory back anyway",
)
class ServerMemoryTest(unittest.TestCase):
    def check(self, mode):
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            self.skipTest("the figures are macOS arm64's")
        with tempfile.TemporaryDirectory() as tmp:
            binary = release_searchd(tmp)
            figures, growth = run_child(SERVER_CHILD, binary, mode, timeout=900)
        self.assertLess(figures["after_mib"], SERVER_BOUND_MIB, f"resident size of `searchd {mode}` after eight 1 MiB writes: {figures}")

    def test_eight_different_writes_of_1_mib_over_serve_leave_what_the_index_holds(self):
        self.check("serve")

    def test_eight_different_writes_of_1_mib_over_mcp_leave_what_the_index_holds(self):
        self.check("mcp")


if __name__ == "__main__":
    unittest.main()
