#!/usr/bin/env python3
"""S6-T30 verifier: a stand-in `searchd` that alters one answer, to show the corrected tests catch it.

Run as SEARCHD_BINARY (via a two-line shell launcher made by the caller), with
REAL_SEARCHD the real binary and FAKE_MODE one of:

  path-nopath      apply ... --changes file.txt/x.json: the path left out of the error line
  path-wrongcause  the same call: a wrong cause ("permission denied")
  path-othername   the same call: the other system's error line (FileNotFound <-> NotDir)
  scan-third       scan ... --time-ms 5: a third capacity message, exit 1
  scan-cursor      scan ... --time-ms 5: an answer with the caller's (empty) cursor on stdout, exit 0
  scan-skip        scan ... --time-ms 5: the line skipped, an empty answer on stdout, exit 0
  scan-stdout      scan ... --time-ms 5: the real refusal, plus a line on stdout
  scan-extra-line  scan ... --time-ms 5: the real refusal, plus one empty line on stderr (second pass)

Every other call passes through to REAL_SEARCHD unchanged.
"""

import os
import subprocess
import sys

MAC = "error: FileNotFound: cannot read file 'file.txt/x.json': no such file or folder\n"
LINUX = "error: NotDir: cannot read file 'file.txt/x.json': a part of the path is not a folder\n"


def main() -> int:
    args = sys.argv[1:]
    mode = os.environ.get("FAKE_MODE", "")
    real = os.environ["REAL_SEARCHD"]
    done = subprocess.run([real, *args], capture_output=True)
    out, err, status = done.stdout, done.stderr.decode("utf-8", errors="replace"), done.returncode
    through_file = args[:1] == ["apply"] and "file.txt/x.json" in args
    budget5 = args[:1] == ["scan"] and args[-2:] == ["--time-ms", "5"]
    if through_file and mode == "path-nopath":
        err = err.replace("'file.txt/x.json'", "'x.json'")
    elif through_file and mode == "path-wrongcause":
        err = err.replace("no such file or folder", "permission denied").replace("a part of the path is not a folder",
                                                                                 "permission denied")
    elif through_file and mode == "path-othername":
        err = LINUX if err == MAC else MAC
    elif budget5 and mode == "scan-third":
        out, err, status = b"", "searchd: SS_ERR_CAPACITY: the pattern is too large (over 8,192 steps)\n", 1
    elif budget5 and mode == "scan-cursor":
        out, err, status = b'{"hits":[],"stopped":"time","next_cursor":null}\n', "", 0
    elif budget5 and mode == "scan-skip":
        out, err, status = b'{"hits":[],"stopped":"none"}\n', "", 0
    elif budget5 and mode == "scan-stdout":
        out = b"page 1\n"
    elif budget5 and mode == "scan-extra-line":
        err += "\n"
    sys.stdout.buffer.write(out)
    sys.stderr.write(err)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
