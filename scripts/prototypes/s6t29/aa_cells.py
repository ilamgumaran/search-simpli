#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 5 (the rule's own noise): read scripts/prototypes/s6t14/summarize.py's output for each
arrangement of an A/A set (three byte-identical builds of 28592b6, each in turn the head) and say how many of the
166 judged cells "fail" in each, and which cells fail in more than one arrangement. Not part of any library.

    python3 -I aa_cells.py SUMMARY_1.txt SUMMARY_2.txt SUMMARY_3.txt
"""
import collections
import re
import sys


def failing(path):
    corpus, cells, totals = None, [], []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^## (\S+)$", line.strip())
        if m:
            corpus = m.group(1)
            continue
        if re.search(r"\s FAIL\s", line):
            cells.append((corpus, line[:44].strip()))
        if re.match(r"^\S+-10k: \d+ cells", line):
            totals.append(line.strip())
    return cells, totals


def main(argv):
    seen = collections.Counter()
    for i, path in enumerate(argv[1:], 1):
        cells, totals = failing(path)
        print(f"arrangement {i} ({path.rsplit('/', 1)[-1]}): {len(cells)} failing of the judged cells")
        for t in totals:
            print(f"  {t}")
        for c in cells:
            print(f"  FAIL {c[0]} {c[1]}")
            seen[c] += 1
    rep = [(c, n) for c, n in seen.items() if n > 1]
    print(f"cells failing in more than one arrangement: {len(rep)}")
    for (corpus, cell), n in sorted(rep):
        print(f"  {corpus} {cell}: {n} arrangements")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
