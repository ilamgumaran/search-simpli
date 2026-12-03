#!/bin/bash
# S6-T29 Part 1: take one timed set of this folder's orders.txt, its five runs in order, only on the orchestrator's
# word that the machine is awake and quiet. Not part of any library.
#   run_set.sh SCRATCH SET [FIRST_RUN [ORDERS]]
# ORDERS (S6-T29 rework 1): an orders file of this folder's form; default this folder's orders.txt. FIRST_RUN 0 =
# from the set's first run.
# SET is a `set:` name of the orders file; its runs are the numbers on its `runs:SET ...` line (from FIRST_RUN on, to
# take owed runs). A read set runs scripts/prototypes/s6t14/run_timing.sh (S6-T14's harness, its load gate before
# every process) with SCRATCH/t/libs, SCRATCH/t/idx and SCRATCH/t/queries, rows to SCRATCH/t/out/query-run<N>.jsonl;
# the writer set (W) runs scripts/prototypes/s6t28/part2/writer_times.py (its gate before every build's turn) with
# SCRATCH/t/bins and SCRATCH/corpora, a new work folder SCRATCH/t/w-<N>-<time>, rows to
# SCRATCH/t/out/writer-run<N>.jsonl. A refused gate stops the set there: the run's partial rows are moved aside to
# SCRATCH/t/out/refused-<time>-<rows file> (never used), and the run and the ones after it are owed, printed, and
# never retried here (no loop, no sleep). Gates are logged in SCRATCH/t/out/gates.txt.
set -u
S="$1"; SET="$2"; FROM="${3:-0}"
here="$(cd "$(dirname "$0")" && pwd)"
ORD="${4:-$here/orders.txt}"
unset SEARCH_SIMPLI_LIBRARY_PATH
T="$S/t"
export GATES="$T/out/gates.txt"
runs=$(grep "^runs:$SET " "$ORD" | cut -d' ' -f2-)
[ -n "$runs" ] || { echo "no runs for set $SET"; exit 3; }
echo "set $SET start $(date '+%Y-%m-%d %H:%M:%S')"
owed=""
for r in $runs; do
  [ "$r" -lt "$FROM" ] && continue
  if [ -n "$owed" ]; then owed="$owed $r"; continue; fi
  if grep -q "^writer$r:" "$ORD"; then   # a writer set (W; rework 1: WR): its runs have writer<N>: lines
    echo "writer run $r start $(date '+%Y-%m-%d %H:%M:%S')"
    python3 -I "$here/../s6t28/part2/writer_times.py" "$r" "$ORD" "$T/bins" "$S/corpora" "$T/w-$r-$(date +%H%M%S)" \
      "$T/out/writer-run$r.jsonl"; rc=$?
    rows="writer-run$r.jsonl"
    echo "writer run $r end $(date '+%Y-%m-%d %H:%M:%S') exit $rc"
  else
    bash "$here/../s6t14/run_timing.sh" "$r" "$ORD" "$T/libs" "$T/idx" "$T/queries" "$T/out"; rc=$?
    rows="query-run$r.jsonl"
  fi
  if [ $rc != 0 ]; then
    owed="$r"
    [ -e "$T/out/$rows" ] && mv "$T/out/$rows" "$T/out/refused-$(date +%H%M%S)-$rows"
  fi
done
echo "set $SET end $(date '+%Y-%m-%d %H:%M:%S')${owed:+; owed: $owed}"
