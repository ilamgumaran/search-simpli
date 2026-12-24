#!/usr/bin/env python3
"""Bytes of index written for each publish, for three ways of keeping a text index.

N read files hold 2,900 bytes of index each (ANCHOR: the research took it from
the repository's measured sizes; here it is a constant). Each publish replaces
`k` files chosen at random. Counted: the bytes of the new part files, and one
mark bit for each file slot of an older part that the publish touches.

- whole:    the whole index is written again (N x 2,900 bytes);
- two parts: one base and one delta. The delta is written whole each time; when
  it holds more than D files it is folded, and the base written again.
  D is the square-root rule, max(k, int(sqrt(2 x N x k))), or "d3's fold rule",
  max(1024, N // 8);
- segments: each publish writes a small segment; four of like size are merged,
  or four smallest when there are more than eight, or one with over 20 % of its
  files replaced (and more than 16 slots).

What it leaves out: the state, the manifest, count corrections, renames,
file-system overhead, the waiting list, search time, and any real engine code.
Also new and deleted files, files of unlike size, and an uneven choice of
files: every file is 2,900 bytes and each is as likely to change as another.
The segment policy is the researcher's reading of the design's rules. The
figures are arithmetic on an invented stream of changes, not measurements of
the engine.

The program is the second researcher's sim2.py of S8-T14 made readable. The
order of the random draws is its.
"""

from __future__ import annotations

import argparse
import math
import random

ANCHOR = 2900
FILES = (400, 1700, 4000, 17000, 48000, 170000)
PUBLISHES = {1: 20000, 50: 3000}


def square_root_fold(files, changed):
    """The delta is folded when it holds more than this many files."""
    return max(changed, int(math.sqrt(2 * files * changed)))


def d3_fold(files):
    return max(1024, files // 8)


def two_parts(files, changed, publishes, fold_at, seed=1):
    """(mean bytes a publish, largest publish, folds, mean share of the files in the delta)."""
    r = random.Random(seed)
    delta = set()
    total = largest = folds = held = 0
    for _ in range(publishes):
        for _ in range(changed):
            delta.add(r.randrange(files))
        if len(delta) > fold_at:
            written = files * ANCHOR
            delta = set()
            folds += 1
        else:
            written = len(delta) * ANCHOR + files / 8
        total += written
        largest = max(largest, written)
        held += len(delta)
    return total / publishes, largest, folds, held / publishes / files


def segments(files, changed, publishes, most=8, marked=.2, seed=1):
    """(mean bytes a publish, largest publish, mean number of segments, merges of
    more than half the files)."""
    r = random.Random(seed)
    slots = {0: files}                        # segment -> files written into it
    live = {0: set(range(files))}             # segment -> files whose newest text it holds
    home = [0] * files                        # file -> segment
    next_id = 1
    total = largest = counted = big = 0
    for _ in range(publishes):
        new = set(r.randrange(files) for _ in range(changed))
        written = len(new) * ANCHOR
        touched = set()
        for f in new:
            old = home[f]
            live[old].discard(f)
            touched.add(old)
            home[f] = next_id
        live[next_id] = new
        slots[next_id] = len(new)
        next_id += 1
        for segment in touched:
            written += slots[segment] / 8
        for segment in [s for s in slots if not live[s]]:
            del slots[segment], live[segment]
        while True:
            order = sorted(slots, key=lambda s: slots[s])
            worn = [s for s in order if len(live[s]) < (1 - marked) * slots[s] and slots[s] > 16]
            if len(order) >= 4 and all(slots[order[i + 1]] <= 2 * slots[order[i]] for i in range(3)):
                take = order[:4]
            elif len(order) > most:
                take = order[:4]
            elif worn:
                take = worn[:1]
            else:
                break
            merged = set().union(*[live[s] for s in take])
            for s in take:
                del slots[s], live[s]
            for f in merged:
                home[f] = next_id
            live[next_id] = merged
            slots[next_id] = len(merged)
            next_id += 1
            written += len(merged) * ANCHOR
            if len(merged) > files / 2:
                big += 1
        total += written
        largest = max(largest, written)
        counted += len(slots)
    return total / publishes, largest, counted / publishes, big


def row(files, changed, publishes=None):
    """The figures of one size: bytes a publish for each way."""
    publishes = publishes or PUBLISHES.get(changed, 3000)
    fold_at = square_root_fold(files, changed)
    return {"files": files, "changed": changed, "publishes": publishes, "fold_at": fold_at,
            "whole": files * ANCHOR,
            "square_root": two_parts(files, changed, publishes, fold_at),
            "d3": two_parts(files, changed, publishes, d3_fold(files)),
            "segments": segments(files, changed, publishes)}


def run(changed_counts=(1, 50)):
    for changed in changed_counts:
        print("files per publish", changed)
        print("   N    whole_MB | D* mean_MB max folds dshare | D=max(1024,N/8) mean | tiers mean_MB max segs bigmerges")
        for files in FILES:
            x = row(files, changed)
            p, q, g = x["square_root"], x["d3"], x["segments"]
            print(f"{files:7d} {x['whole'] / 1e6:7.2f} | {x['fold_at']:5d} {p[0] / 1e6:6.3f} {p[1] / 1e6:6.1f} "
                  f"{p[2]:5d} {p[3]:.3f} | {q[0] / 1e6:6.2f} | {g[0] / 1e6:6.3f} {g[1] / 1e6:6.1f} {g[2]:4.1f} {g[3]}",
                  flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--files-per-publish", type=int, action="append", metavar="K",
                        help="files replaced by each publish (default: 1, then 50; 20,000 publishes for 1, else 3,000)")
    args = parser.parse_args(argv)
    if args.files_per_publish and min(args.files_per_publish) < 1:
        parser.error("K is 1 or more")
    run(args.files_per_publish or (1, 50))


if __name__ == "__main__":
    main()
