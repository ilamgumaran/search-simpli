#!/usr/bin/env python3
"""Measure whether a corpus is like language (S9-T26 ruling 4).

    python3 scripts/ladder/text_stats.py <folder with corpus/ and manifest.jsonl> [--index DIR]

Over the eligible files of each track and of all: bytes, files, words in all,
distinct words, the share of distinct words seen once, the slope of the log of a
word's count against the log of its rank, and bytes of text for each word. A
word is a run of letters and digits, lower-cased (this is not the engine's
analyzer). With `--index DIR`, the bytes under DIR for each byte of eligible
text. Standard library only.
"""
import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

WORD = re.compile(r"[^\W_]+", re.UNICODE)


def slope(counts: list, low: int = 10, high: int = 10_000) -> float:
    """Least squares of log count on log rank, ranks `low` to `high` (counts
    sorted downwards), one point for each rank."""
    high = min(high, len(counts))
    if high - low < 2:
        return float("nan")
    xs = [math.log(rank) for rank in range(low, high + 1)]
    ys = [math.log(counts[rank - 1]) for rank in range(low, high + 1)]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def summary(counter: Counter, size: int, files: int) -> dict:
    counts = sorted(counter.values(), reverse=True)
    words = sum(counts)
    once = sum(1 for c in counts if c == 1)
    return {"files": files, "bytes": size, "words": words, "distinct_words": len(counts),
            "share_of_distinct_seen_once": round(once / len(counts), 4) if counts else 0.0,
            "slope_rank_10_to_10000": round(slope(counts), 3),
            "bytes_per_word": round(size / words, 3) if words else 0.0}


def measure(top: Path) -> dict:
    counters, sizes, files = {}, Counter(), Counter()
    with open(top / "manifest.jsonl", "r", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            row = json.loads(line)
            if row["status"] != "eligible":
                continue
            track = row["track"]
            data = (top / "corpus" / row["path"]).read_bytes()
            counters.setdefault(track, Counter()).update(WORD.findall(data.decode("utf-8").lower()))
            sizes[track] += len(data)
            files[track] += 1
    out = {track: summary(counters[track], sizes[track], files[track]) for track in sorted(counters)}
    whole = Counter()
    for counter in counters.values():
        whole.update(counter)
    out["all"] = summary(whole, sum(sizes.values()), sum(files.values()))
    return out


def folder_bytes(folder: Path) -> int:
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Is the corpus like language?")
    parser.add_argument("top", type=Path)
    parser.add_argument("--index", type=Path)
    args = parser.parse_args(argv)
    out = measure(args.top)
    if args.index:
        size = folder_bytes(args.index)
        out["index"] = {"bytes": size, "bytes_per_byte_of_text": round(size / out["all"]["bytes"], 4)}
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
