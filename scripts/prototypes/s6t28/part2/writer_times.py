#!/usr/bin/env python3
"""S6-T28 Part 2, ruling P3: the time a full build and a one-file update take, per `searchd` build, for the timing
orders in this folder's `orders.txt` (the `writer<N>:` and `wcorpora<N>:` lines). Not part of any library.

    writer_times.py RUN ORDERS BINS_DIR CORPORA_DIR WORK OUT.jsonl [ROUNDS]

BINS_DIR/<build>/searchd; CORPORA_DIR/<corpus> the folders. WORK must not exist; the script makes it and leaves
its indexes there (remove it by its literal path afterwards). For each corpus of the run, in each build's turn
(the order `writer<RUN>:` gives), after the load gate (`../../s6t14/gate.sh`, refused: exit 1, not retried):

- ROUNDS (default 5) full builds, `index <corpus> --out WORK/<build>-<corpus>-b<k> --filename-index`;
- one build of a copy of the corpus (`cp -c -R`), then ROUNDS one-file updates of it, each after the same file's
  bytes change (a line appended: the update reads and hashes every file, makes that file's chunks and profile
  again, carries the rest), `index <copy> --out <index> --filename-index --update --keep-generations 2`.

Each run is timed on the awake clock (`CLOCK_UPTIME_RAW`) and the boot clock (`CLOCK_MONOTONIC_RAW`); a run where
the boot clock ran more than 50 ms ahead (a sleep inside it) is marked `slept` and not used. One JSON row per
timed process: run, build, corpus, kind (`build` or `update`), round, ms, slept, load before.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

AWAKE = time.CLOCK_UPTIME_RAW
BOOT = time.CLOCK_MONOTONIC_RAW
GATE = Path(__file__).resolve().parents[2] / "s6t14" / "gate.sh"


def timed(cmd: list[str]) -> tuple[float, bool]:
    b0 = time.clock_gettime_ns(BOOT)
    a0 = time.clock_gettime_ns(AWAKE)
    subprocess.run(cmd, check=True, capture_output=True)
    a1 = time.clock_gettime_ns(AWAKE)
    b1 = time.clock_gettime_ns(BOOT)
    return (a1 - a0) / 1e6, (b1 - b0) - (a1 - a0) > 50_000_000


def order(orders: Path, key: str) -> list[str]:
    for line in orders.read_text(encoding="utf-8").splitlines():
        if line.startswith(key + ":"):
            return line.split(":", 1)[1].split()
    raise SystemExit(f"no {key} in {orders}")


def main(argv: list[str]) -> int:
    if len(argv) < 6:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    run, orders, bins, corpora_dir, work, out = argv[0], Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[4]), Path(argv[5])
    rounds = int(argv[6]) if len(argv) > 6 else 5
    builds, corpora = order(orders, f"writer{run}"), order(orders, f"wcorpora{run}")
    work.mkdir()
    with out.open("a", encoding="utf-8") as rows:
        for corpus in corpora:
            folder = corpora_dir / corpus
            for build in builds:
                gate = subprocess.run(["bash", str(GATE), f"s6t28 w{run} {corpus} {build}"], capture_output=True,
                                      text=True)
                if gate.returncode != 0:
                    print(f"run {run}: gate refused before {corpus} {build}: {gate.stdout.strip()}")
                    return 1
                searchd = str(bins / build / "searchd")

                def row(kind: str, k: int, ms: float, slept: bool) -> None:
                    rows.write(json.dumps({"run": run, "build": build, "corpus": corpus, "kind": kind, "round": k,
                                           "ms": round(ms, 3), "slept": slept,
                                           "load_before": list(os.getloadavg())}) + "\n")
                    rows.flush()
                for k in range(rounds):
                    ms, slept = timed([searchd, "index", str(folder), "--out", str(work / f"{build}-{corpus}-b{k}"),
                                       "--filename-index"])
                    row("build", k, ms, slept)
                copy = work / f"{build}-{corpus}-copy"
                subprocess.run(["cp", "-c", "-R", str(folder), str(copy)], check=True)
                index = work / f"{build}-{corpus}-upd"
                subprocess.run([searchd, "index", str(copy), "--out", str(index), "--filename-index"], check=True,
                               capture_output=True)
                first = sorted(p for p in copy.rglob("*") if p.is_file() and not p.name.startswith("."))[0]
                for k in range(rounds):
                    with first.open("ab") as handle:
                        handle.write(f"changed {k}\n".encode())
                    ms, slept = timed([searchd, "index", str(copy), "--out", str(index), "--filename-index",
                                       "--update", "--keep-generations", "2"])
                    row("update", k, ms, slept)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
