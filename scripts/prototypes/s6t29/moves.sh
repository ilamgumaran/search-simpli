#!/bin/bash
# S6-T29 rework 1 (V2): how many judged cells each build that holds main's read-path code moves against main, by
# speed.py's own sorting (faster: d <= -T, slower: d >= T, T = max(10 us, 1 % of main)) — main2 (main's bytes again)
# and every never-run-code control, per mode, from the committed rows. Not part of any library; not a rule.
#   moves.sh REPO
set -u
R="$1"
T="$R/docs/evidence/s6-t29/timing"
one() {  # one LABEL MAIN VARIANTS RUNS...   (RUNS: numbers in S6-T29's timing folder, or one folder of rows)
  local label="$1" main="$2" vs="$3"; shift 3
  local rows=()
  if [ -d "$1" ]; then rows=("$1"/query-run*.jsonl); else for r in "$@"; do rows+=("$T/query-run$r.jsonl"); done; fi
  echo "== $label (main $main; runs ${*##$R/})"
  python3 -I "$R/scripts/prototypes/s6t29/speed.py" "$main" "$vs" "${rows[@]}" | python3 -I -c '
import re, sys, collections
tot = collections.defaultdict(lambda: [0, 0, 0]); pf = collections.Counter()
for l in sys.stdin:
    if not re.match(r"^\S+-10k\s", l):
        continue
    corp = l.split()[0]
    for m in re.finditer(r"(\S+): (\d+)/(\d+)/(\d+), ", l):
        t = tot[m.group(1)]
        t[0] += int(m[2]); t[1] += int(m[3]); t[2] += int(m[4])
        if corp == "prose-10k" and (" warm filename " in l or " warm both " in l):
            pf[m.group(1)] += int(m[4])
for v, t in tot.items():
    print(f"  {v}: slower by T {t[2]}, faster by T {t[0]}, within {t[1]} (of {sum(t)}); slower among prose warm filename and both: {pf[v]}")
'
}
one "O pair set" Omain Omain2,OclB,OciB,OclC,OciC 11 12 13 14 15
one "F pair set" Fmain Fmain2,Fcl,Fci 51 52 53 54 55
one "M pair set" Mmain Mmain2,MclB,MciB,MclC,MciC 61 62 63 64 65
one "A/A in S" Saa1 Saa2,Saa3,Scl,Sci 21 22 23 24 25
one "A/A in O" Oaa1 Oaa2,Oaa3,Ocl,Oci 31 32 33 34 35
one "S6-T28 first timing set, S" main main2,cl,ci "$R/docs/evidence/s6-t28/timing"
one "S6-T28 rework 4 timing set, S" main main2,cl,ci "$R/docs/evidence/s6-t28/rework4-timing"
