#!/usr/bin/env python3
"""S6-T28 Part 1: `main`'s build and update wall times, the base the profile's added cost is set against.

    build_times.py SEARCHD WORK ROUNDS FOLDER...

WORK must not exist; the script makes it and leaves its indexes there (remove it by its literal path afterwards).
For each FOLDER: ROUNDS fresh builds (`searchd index FOLDER --out WORK/<name>-<k> --filename-index`), then on a copy
of the folder ROUNDS updates, each after one file's modification time is moved 60 s on (bytes unchanged:
`index --update` reads and hashes every file and rewrites the generation). Each run is timed on the awake clock
(`CLOCK_UPTIME_RAW`, stops in a sleep) and the boot clock (`CLOCK_MONOTONIC_RAW`, runs through one); a run where the
boot clock ran more than 50 ms ahead is thrown out and counted. Prints the least, the median, the most and the
spread ((most - least) / least) of the kept runs.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

AWAKE = time.CLOCK_UPTIME_RAW
BOOT = time.CLOCK_MONOTONIC_RAW


def timed(cmd: list[str]) -> tuple[float, bool]:
    b0 = time.clock_gettime_ns(BOOT)
    a0 = time.clock_gettime_ns(AWAKE)
    subprocess.run(cmd, check=True, capture_output=True)
    a1 = time.clock_gettime_ns(AWAKE)
    b1 = time.clock_gettime_ns(BOOT)
    return (a1 - a0) / 1e6, (b1 - b0) - (a1 - a0) > 50_000_000


def summary(name: str, times: list[float], thrown: int) -> str:
    t = sorted(times)
    return (f"{name:<26} least_ms {t[0]:>9.1f} median_ms {t[len(t) // 2]:>9.1f} most_ms {t[-1]:>9.1f} "
            f"spread_pct {100 * (t[-1] - t[0]) / t[0]:>6.1f} kept {len(t)} thrown {thrown}")


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    searchd, work, rounds, folders = argv[0], Path(argv[1]), int(argv[2]), [Path(f) for f in argv[3:]]
    work.mkdir()
    for folder in folders:
        print(f"{folder.name}: wall clock start {time.strftime('%H:%M:%S')}")
        builds, thrown = [], 0
        for k in range(rounds):
            ms, slept = timed([searchd, "index", str(folder), "--out", str(work / f"{folder.name}-{k}"),
                               "--filename-index"])
            if slept:
                thrown += 1
            else:
                builds.append(ms)
        print(summary(f"{folder.name} build", builds, thrown))
        copy = work / f"{folder.name}-copy"
        subprocess.run(["cp", "-c", "-R", str(folder), str(copy)], check=True)
        index = work / f"{folder.name}-upd"
        subprocess.run([searchd, "index", str(copy), "--out", str(index), "--filename-index"], check=True,
                       capture_output=True)
        first = sorted(p for p in copy.rglob("*") if p.is_file() and not p.name.startswith("."))[0]
        updates, thrown = [], 0
        for k in range(rounds):
            st = os.stat(first)
            os.utime(first, ns=(st.st_atime_ns, st.st_mtime_ns + 60 * 10**9))
            ms, slept = timed([searchd, "index", str(copy), "--out", str(index), "--filename-index", "--update",
                               "--keep-generations", "2"])
            if slept:
                thrown += 1
            else:
                updates.append(ms)
        print(summary(f"{folder.name} update (1 touched)", updates, thrown))
        print(f"{folder.name}: wall clock end {time.strftime('%H:%M:%S')}; load {os.getloadavg()[0]:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
