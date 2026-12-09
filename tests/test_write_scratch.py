"""S6-T38 ruling 16: a writer killed while its scratch files are mapped leaves nothing behind.

An update over an existing generation writes the new generation's large sections to
unlinked scratch files in the index folder and maps them (`zig/src/core/write_scratch.zig`).
The files are unlinked as soon as they are open, so a process that dies at any moment (a
signal that cannot be caught) leaves no name for them: the system frees the pages with the
process. This test shows it on the real library:

1. A child process builds an index of 1,500 small files, then applies updates (60 changed
   and 20 added files each, a pure function of the update's number) in a loop, until the
   parent kills it with SIGKILL after a delay that differs in every round.
2. The parent lists the folder: only the names a generation, the lease and the state may
   have (`documents-N.hybseg`, `lexical-N.hyblex`, `filenames-N.hybseg`, `filename-lexical-N.hyblex`,
   `source-N.hybsrc`, `state-N.hybstate`, `profile-N.hybprf`, `MANIFEST`, `WRITER.LOCK`,
   `INDEX-STATE.json`), and at most one temporary of the publish itself (a hexadecimal name
   it had already created when it was killed: the publish is S6-T37's and is not changed; the
   next write leaves it as it was and adds none). A scratch file cannot be such a name for
   longer than the instant between its creation and its unlink.
3. A second child applies the next update to that folder; the parent applies the same
   updates, uninterrupted, to a fresh folder up to the generation the killed run reached,
   then the same next update, and compares the bytes of every file of the new generation
   (and `MANIFEST`) of the two folders: they are identical.

macOS and Linux (the library is the shipped macOS arm64 one, or SEARCH_SIMPLI_LIBRARY_PATH).
"""

import hashlib
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
ROUNDS = 6
DELAYS = [0.15, 0.4, 0.7, 1.0, 1.4, 1.9]  # seconds after the child's first build is done
ALLOWED = re.compile(
    r"^(documents-\d+\.hybseg|lexical-\d+\.hyblex|filenames-\d+\.hybseg|filename-lexical-\d+\.hyblex"
    r"|source-\d+\.hybsrc|state-\d+\.hybstate|profile-\d+\.hybprf|MANIFEST|WRITER\.LOCK|INDEX-STATE\.json)$"
)
TEMPORARY = re.compile(r"^[0-9a-f]{8,}(\..*)?$")

CHILD = r"""
import base64, ctypes, json, os, random, sys
lib = ctypes.CDLL(sys.argv[1])
lib.ss_apply_changes.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
lib.ss_apply_changes.restype = ctypes.c_void_p
lib.ss_free.argtypes = [ctypes.c_void_p]
lib.ss_free.restype = None
lib.ss_last_error.restype = ctypes.c_char_p
index, first, last = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])  # updates first..last (last < 0: until killed)
syllables = ["ka", "lo", "mi", "ra", "tu", "ve", "so", "ni", "pa", "du", "be", "zo", "fi", "gra", "plu", "sten", "dor", "quil", "wam", "hex"]
vr = random.Random(5)
vocabulary = ["".join(vr.choice(syllables) for _ in range(vr.randint(2, 4))) for _ in range(20000)]
def text(seed):
    rng = random.Random(seed)
    size = rng.randint(1000, 3000)
    out, total = [], 0
    while total < size:
        word = rng.choice(vocabulary) + str(rng.randint(0, 99999))
        out.append(word)
        total += len(word) + 1
    return " ".join(out).encode()[:size]
def change(op, number, seed):
    return {"op": op, "root_id": "r1", "path": "d%d/f%d.md" % (number // 100, number), "content_base64": base64.b64encode(text(seed)).decode()}
def apply(request):
    result = lib.ss_apply_changes(index.encode(), json.dumps(request).encode(), b'{"keep_generations":2}')
    if not result:
        sys.exit("ss_apply_changes failed: " + lib.ss_last_error().decode())
    lib.ss_free(result)
def update(k):
    changes = [change("change", (k * 60 + i) % 1500, 100000 + k * 1000 + i) for i in range(60)]
    changes += [change("add", 1500 + k * 20 + i, 500000 + k * 1000 + i) for i in range(20)]
    apply({"changes": changes})
if first == 0:
    apply({"roots": [{"root_id": "r1", "label": "r1", "kind": "host"}], "changes": [change("add", i, i) for i in range(1500)]})
    first = 1
print("ready", flush=True)
k = first
while last < 0 or k <= last:
    update(k)
    k += 1
"""


def library_path():
    override = os.environ.get("SEARCH_SIMPLI_LIBRARY_PATH")
    if override:
        return override
    if platform.system() == "Darwin" and platform.machine() == "arm64" and SHIPPED.exists():
        return str(SHIPPED)
    return None


STATUS = r"""
import ctypes, json, sys
lib = ctypes.CDLL(sys.argv[1])
lib.ss_open.argtypes = [ctypes.c_char_p]
lib.ss_open.restype = ctypes.c_void_p
lib.ss_status.argtypes = [ctypes.c_void_p]
lib.ss_status.restype = ctypes.c_void_p
lib.ss_close.argtypes = [ctypes.c_void_p]
lib.ss_close.restype = None
handle = lib.ss_open(sys.argv[2].encode())
if not handle:
    sys.exit("ss_open failed")
status = json.loads(ctypes.string_at(lib.ss_status(handle)).decode())
lib.ss_close(handle)
print(status["generation"])
"""


def generation(folder):
    done = subprocess.run([sys.executable, "-I", "-c", STATUS, library_path(), folder], capture_output=True, text=True, timeout=120)
    if done.returncode != 0:
        raise AssertionError(done.stderr or done.stdout)
    return int(done.stdout.strip().splitlines()[-1])


def digests(folder, names):
    return {name: hashlib.sha256(Path(folder, name).read_bytes()).hexdigest() for name in names}


def current_files(folder, number):
    return sorted(
        name for name in os.listdir(folder)
        if name == "MANIFEST" or re.search(r"-%d\.[a-z]+$" % number, name)
    )


@unittest.skipUnless(library_path(), "needs the shipped macOS arm64 library or SEARCH_SIMPLI_LIBRARY_PATH")
class KilledWriterTest(unittest.TestCase):
    def run_child(self, index, first, last, timeout=300):
        done = subprocess.run([sys.executable, "-I", "-c", CHILD, library_path(), index, str(first), str(last)], capture_output=True, text=True, timeout=timeout)
        self.assertEqual(done.returncode, 0, done.stderr or done.stdout)

    def test_a_writer_killed_with_a_signal_leaves_no_scratch_and_the_next_write_is_byte_identical(self):
        skipped = []
        for round_number in range(ROUNDS):
            with self.subTest(round=round_number), tempfile.TemporaryDirectory() as tmp:
                index = os.path.join(tmp, "index")
                child = subprocess.Popen([sys.executable, "-I", "-c", CHILD, library_path(), index, "0", "-1"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    self.assertEqual(child.stdout.readline().strip(), "ready")  # the first build is done
                    time.sleep(DELAYS[round_number % len(DELAYS)] + 0.013 * round_number)
                    child.send_signal(signal.SIGKILL)
                    child.wait(timeout=60)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait()
                self.assertEqual(child.returncode, -signal.SIGKILL)
                strays = [name for name in os.listdir(index) if not ALLOWED.match(name)]
                self.assertTrue(all(TEMPORARY.match(name) for name in strays) and len(strays) <= 1, f"names left in the folder: {strays}")
                reached = generation(index)
                self.assertGreaterEqual(reached, 1)
                # the next write succeeds on the folder the kill left
                self.run_child(index, reached, reached)  # update number `reached` is generation reached + 1
                after = generation(index)
                self.assertGreaterEqual(after, reached + 1)
                # a temporary the killed publish had made (the publish is S6-T37's and does not remove it: the same
                # happens on `main`) stays as it was; the next write adds none
                self.assertEqual(sorted(name for name in os.listdir(index) if not ALLOWED.match(name)), sorted(strays))
                for name in strays:
                    print(f"\nround {round_number}: stray {name}, {os.path.getsize(os.path.join(index, name))} bytes (the publish's own temporary)")
                if after != reached + 1:
                    # the kill came inside the publish, after it had linked a section of generation reached + 1: that
                    # name is a trace, and the next write numbers above every trace (`generation_alloc`), so its
                    # bytes carry another number and are not compared with the reference's
                    skipped.append(round_number)
                    print(f"\nround {round_number}: killed inside the publish; the next write is generation {after}")
                    continue
                # the same updates, uninterrupted, in a fresh folder
                reference = os.path.join(tmp, "reference")
                self.run_child(reference, 0, reached)
                self.assertEqual(generation(reference), after)
                names = current_files(index, after)
                self.assertEqual(names, current_files(reference, after))
                self.assertEqual(digests(index, names), digests(reference, names))
                print(f"\nround {round_number}: killed after generation {reached}; {len(names)} files of generation {after} identical")
        self.assertLessEqual(len(skipped), ROUNDS - 3, "most rounds must end in a byte comparison")


if __name__ == "__main__":
    unittest.main()
