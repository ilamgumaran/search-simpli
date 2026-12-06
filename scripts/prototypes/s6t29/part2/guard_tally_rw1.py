#!/usr/bin/env python3
# S6-T29 Part 2 rework 1: per guard_runs.sh output file, the verdicts, and per query the growth and 10k ranges and
# which assertion failed in how many runs, read from the test's own AssertionError lines. Not part of any library.
#   python3 -I guard_tally_rw1.py OUT/NAME.jsonl ...
import json, sys, re
from collections import Counter, defaultdict
for path in sys.argv[1:]:
    runs=[json.loads(l) for l in open(path)]
    verdicts=Counter(r["verdict"].split(" ")[0] for r in runs)
    print(path.rsplit("/",2)[-2:], "runs", len(runs), dict(verdicts), "starts", runs[0].get("start"), "-", runs[-1].get("start"), "load", runs[0]["load"], "->", runs[-1]["load"])
    per=defaultdict(Counter); g=defaultdict(list); m=defaultdict(list)
    for r in runs:
        for q in r["rows"]:
            g[q["query"]].append(q["growth"]); m[q["query"]].append(q["ms_10k"])
        for f in r.get("fails",[]):
            mm=re.search(r": (10k/1k growth|10k p50 \(ms\)) for '(.*)'$", f)
            per[mm.group(2)]["growth" if mm.group(1).startswith("10k/1k") else "2ms"]+=1
    for q in g:
        print(f"  {q[:28]:28} growth {min(g[q]):.2f}-{max(g[q]):.2f}  10k {min(m[q]):.4f}-{max(m[q]):.4f} ms  fails {dict(per[q])}")
