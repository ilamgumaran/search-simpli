#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 6: from rule6_all.sh's output, the cells that fail the rule as it is in more than one
judgement (and in which), and the cells S6-T28's two heads failed in common. Not part of any library.

    python3 -I rule6_repeats.py RULE6_OUTPUT.txt
"""
import collections
import re
import sys


def main(argv):
    lab, fails = None, {}
    for line in open(argv[1], encoding="utf-8"):
        m = re.match(r"^(.*): (\d+) judged cells", line)
        if m:
            lab = m.group(1)
            continue
        m = re.match(r"^\s+rule\s+max\(10us,1%\): (\d+) fail(?:: (.*))?", line)
        if m and lab:
            fails[lab] = [re.sub(r" \(.*", "", c) for c in (m.group(2) or "").split("; ") if c]
    count = collections.Counter(x for cells in fails.values() for x in cells)
    print("cells failing the rule as it is in more than one judgement, with the judgements:")
    for cell, n in count.most_common():
        if n > 1:
            print(f"  {cell}: {n}: " + "; ".join(l for l, c in fails.items() if cell in c))
    a, b = set(fails["s6-t28/timing head"]), set(fails["s6-t28/rework4-timing head"])
    print(f"S6-T28's two heads (bf54bd3; rework 4's) failing cells in common: {len(a & b)}: {sorted(a & b)}")
    for x, y in (("s6-t21/timing head", "s6-t21/timing/retake head"), ("s6-t25/timing head", "s6-t25/timing/retake head"),
                 ("S6-T29 pair F-B", "S6-T29 pair F-C")):
        print(f"{x} and {y} (the same builds timed twice): failing cells in common: {len(set(fails[x]) & set(fails[y]))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
