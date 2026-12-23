#!/usr/bin/env python3
"""S6-T28 Part 2, ruling P3: the time the profile adds to a full build, a one-file update and an open with one
query, `main`'s `searchd` against the head's. Not part of any library; not the timing rule's run.

    p3_times.py MAIN HEAD WORK ROUNDS FOLDER...

WORK must not exist; the script makes it and leaves its indexes there (remove it by its literal path afterwards).
For each FOLDER, the two builds alternate, `main` first in even rounds and the head first in odd ones:

- build: ROUNDS fresh builds each, `searchd index FOLDER --out WORK/<b>-<name>-b<k> --filename-index`;
- update: each build gets its own copy of FOLDER (`cp -c -R`) and an index of it; then ROUNDS updates each, every
  one after a line is appended to the copy's first file (its bytes change: the update hashes every file, makes that
  file's chunks and, on the head, its profile again, and carries the rest),
  `index <copy> --out <index> --filename-index --update --keep-generations 2`;
- open: ROUNDS `searchd query <index> <word> --json` each (a process start, the open and one query) on the build's
  own first full build, the word the first one of four or more letters in the folder's first file.

Each run is timed on the awake clock (`CLOCK_UPTIME_RAW`, stops in a sleep) and the boot clock
(`CLOCK_MONOTONIC_RAW`, runs through one); a run where the boot clock ran more than 50 ms ahead is thrown out and
counted. Prints per folder, kind and build the least, the median, the most and the spread ((most - least) / least)
of the kept runs, the head's added time on the medians, and the 1-, 5- and 15-minute load before and after.
"""

from __future__ import annotations

import os
import re
import statistics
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


def load() -> str:
    return " ".join(f"{x:.2f}" for x in os.getloadavg())


def files_of(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith("."))


def main(argv: list[str]) -> int:
    if len(argv) < 5:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    bins = {"main": argv[0], "head": argv[1]}
    work, rounds, folders = Path(argv[2]), int(argv[3]), [Path(f) for f in argv[4:]]
    work.mkdir()
    for folder in folders:
        name = folder.name
        print(f"{name}: start {time.strftime('%H:%M:%S')}, load before {load()}", flush=True)
        kept = {(kind, b): [] for kind in ("build", "update", "open") for b in bins}
        thrown = {key: 0 for key in kept}

        def order(k: int) -> list[str]:
            return ["main", "head"] if k % 2 == 0 else ["head", "main"]

        def record(kind: str, b: str, ms: float, slept: bool) -> None:
            if slept:
                thrown[(kind, b)] += 1
            else:
                kept[(kind, b)].append(ms)

        for k in range(rounds):
            for b in order(k):
                record("build", b, *timed([bins[b], "index", str(folder), "--out", str(work / f"{b}-{name}-b{k}"),
                                           "--filename-index"]))
        copies = {}
        for b in bins:
            copy = work / f"{b}-{name}-copy"
            subprocess.run(["cp", "-c", "-R", str(folder), str(copy)], check=True)
            index = work / f"{b}-{name}-upd"
            subprocess.run([bins[b], "index", str(copy), "--out", str(index), "--filename-index"], check=True,
                           capture_output=True)
            copies[b] = (files_of(copy)[0], index, copy)
        for k in range(rounds):
            for b in order(k):
                first, index, copy = copies[b]
                with first.open("ab") as handle:
                    handle.write(f"changed {k}\n".encode())
                record("update", b, *timed([bins[b], "index", str(copy), "--out", str(index), "--filename-index",
                                            "--update", "--keep-generations", "2"]))
        text = files_of(folder)[0].read_text(encoding="utf-8", errors="replace")
        word = next(iter(re.findall(r"[^\W\d_]{4,}", text)), "note").lower()
        for k in range(rounds):
            for b in order(k):
                record("open", b, *timed([bins[b], "query", str(work / f"{b}-{name}-b0"), word, "--json"]))
        print(f"{name}: end {time.strftime('%H:%M:%S')}, load after {load()}; open query word {word!r}")
        for kind in ("build", "update", "open"):
            medians = {}
            for b in bins:
                t = sorted(kept[(kind, b)])
                medians[b] = statistics.median(t)
                print(f"  {name:<11} {kind:<6} {b:<4} least_ms {t[0]:>9.1f} median_ms {medians[b]:>9.1f} "
                      f"most_ms {t[-1]:>9.1f} spread_pct {100 * (t[-1] - t[0]) / t[0]:>6.1f} "
                      f"kept {len(t)} thrown {thrown[(kind, b)]}")
            added = medians["head"] - medians["main"]
            print(f"  {name:<11} {kind:<6} added by the head: {added:+.1f} ms ({100 * added / medians['main']:+.1f} %"
                  " on the medians)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
