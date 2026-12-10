"""S6-T39 ruling 15: a write over an existing index in a folder with room for its sections once
succeeds, and with less room fails cleanly.

Opt-in, macOS only: the test is skipped unless SEARCH_SIMPLI_FULL_FOLDER_SCRATCH names an
existing directory in which it may make, mount and remove a small disk image (`hdiutil`, no
privilege, nothing outside that directory). A real full disk cannot be made without privilege
on GitHub's Linux runner (a quota gives EFBIG, not ENOSPC), so there the Zig test
`named_scratch_test.zig` ("a refused sync of a named section ...") and the refusal seams of
`write_scratch_test.zig` stand in for it.

The series is the twelve calls of 2,000 small files of 1 to 3 KB (a term-heavy vocabulary,
seed 11) of S6-T38's and this task's measurements, `keep_generations` 2. On 0.13.7 the twelfth
call needs about twice the new generation's sections and fails in a 340 MB image; on this build
it needs them once (the generation is 97.5 MB, the folder is 193 MB before the call and 290 MB
at its highest) and succeeds, and in a 255 MB image it fails at the twelfth call with
`NoSpaceLeft`, leaving the previous generation whole and no name of the temporary shape.
"""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
SCRATCH = os.environ.get("SEARCH_SIMPLI_FULL_FOLDER_SCRATCH")
ROOM_MB = 340
LESS_MB = 255
TEMP = re.compile(r"^ss-tmp-[0-9a-f]{16}\.part$")


def library_path():
    override = os.environ.get("SEARCH_SIMPLI_LIBRARY_PATH")
    if override:
        return override
    return str(SHIPPED) if SHIPPED.exists() else None


CHILD = r"""
import base64, ctypes, hashlib, json, os, random, sys
lib = ctypes.CDLL(sys.argv[1])
lib.ss_apply_changes.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
lib.ss_apply_changes.restype = ctypes.c_void_p
lib.ss_free.argtypes = [ctypes.c_void_p]
lib.ss_free.restype = None
lib.ss_last_error.restype = ctypes.c_char_p
index, volume = sys.argv[2], sys.argv[3]
rng = random.Random(11)
syl = ["ka", "lo", "mi", "ra", "tu", "ve", "so", "ni", "pa", "du", "be", "zo", "fi", "gra", "plu", "sten", "dor", "quil", "wam", "hex"]
vocab = ["".join(rng.choice(syl) for _ in range(rng.randint(2, 4))) for _ in range(40000)]
def text(size):
    out, total = [], 0
    while total < size:
        w = rng.choice(vocab) + str(rng.randint(0, 99999)); out.append(w); total += len(w) + 1
    return " ".join(out).encode()[:size]
def names():
    return sorted(os.listdir(index)) if os.path.isdir(index) else []
def digests():
    return {n: hashlib.sha256(open(os.path.join(index, n), "rb").read()).hexdigest() for n in names() if n != "WRITER.LOCK"}
for n in range(12):
    changes = [{"op": "add", "root_id": "r1", "path": "dir%d/f%d_%d.md" % (n, n, i), "content_base64": base64.b64encode(text(rng.randint(1000, 3000))).decode()} for i in range(2000)]
    req = {"changes": changes}
    if n == 0:
        req["roots"] = [{"root_id": "r1", "label": "r1", "kind": "host"}]
    before = digests()
    result = lib.ss_apply_changes(index.encode(), json.dumps(req).encode(), b'{"keep_generations":2}')
    st = os.statvfs(volume)
    line = {"call": n + 1, "ok": bool(result), "free_bytes": st.f_bfree * st.f_frsize}
    if result:
        lib.ss_free(result)
        line["manifest"] = hashlib.sha256(open(os.path.join(index, "MANIFEST"), "rb").read()).hexdigest()
    else:
        line["error"] = lib.ss_last_error().decode()
        line["unchanged"] = digests() == before
        line["names"] = names()
    print(json.dumps(line), flush=True)
    if not result:
        break
"""


@unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", "macOS arm64 only (hdiutil)")
@unittest.skipUnless(SCRATCH and os.path.isdir(SCRATCH), "opt-in: SEARCH_SIMPLI_FULL_FOLDER_SCRATCH names a directory for a small disk image")
@unittest.skipUnless(library_path(), "needs the shipped macOS arm64 library or SEARCH_SIMPLI_LIBRARY_PATH")
class FullFolderTest(unittest.TestCase):
    def run_series(self, megabytes):
        image = os.path.join(SCRATCH, f"full-folder-{megabytes}.sparseimage")
        mount = os.path.join(SCRATCH, f"full-folder-{megabytes}-mount")
        os.makedirs(mount, exist_ok=True)
        if os.path.exists(image):
            os.unlink(image)
        subprocess.run(["hdiutil", "create", "-size", f"{megabytes}m", "-fs", "APFS", "-volname", "t39full", "-type", "SPARSE", image], check=True, capture_output=True)
        attached = False
        try:
            subprocess.run(["hdiutil", "attach", image, "-mountpoint", mount, "-nobrowse"], check=True, capture_output=True)
            attached = True
            index = os.path.join(mount, "index")
            os.makedirs(index)
            done = subprocess.run([sys.executable, "-I", "-c", CHILD, library_path(), index, mount], capture_output=True, text=True, timeout=900)
            lines = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
            self.assertTrue(lines, done.stderr)
            leftover = [name for name in os.listdir(index) if TEMP.match(name)]
            return lines, leftover
        finally:
            if attached:
                subprocess.run(["hdiutil", "detach", mount], capture_output=True)
            if os.path.exists(image):
                os.unlink(image)
            shutil.rmtree(mount, ignore_errors=True)

    def test_room_for_the_sections_once_succeeds_and_less_fails_cleanly(self):
        lines, leftover = self.run_series(ROOM_MB)
        self.assertEqual(len(lines), 12, lines[-1])
        self.assertTrue(all(line["ok"] for line in lines), lines[-1])
        self.assertEqual(leftover, [])
        print(f"\nS6-T39 ruling 15: {ROOM_MB} MB image: 12 calls succeeded, {lines[-1]['free_bytes'] / 1e6:.1f} MB free after the twelfth, no name of the shape left")
        lines, leftover = self.run_series(LESS_MB)
        failed = lines[-1]
        self.assertFalse(failed["ok"], "the series must fail in the smaller image")
        self.assertIn("NoSpaceLeft", failed["error"])
        self.assertTrue(failed["unchanged"], "a failed write must leave every file as it was")
        self.assertEqual(leftover, [])
        self.assertEqual([n for n in failed["names"] if TEMP.match(n)], [])
        self.assertGreaterEqual(failed["call"], 9, "this build needs the sections once: the failure comes late")
        print(f"\nS6-T39 ruling 15: {LESS_MB} MB image: call {failed['call']} failed with NoSpaceLeft, {failed['free_bytes'] / 1e6:.1f} MB free, every file as before, no name of the shape left")


if __name__ == "__main__":
    unittest.main()
