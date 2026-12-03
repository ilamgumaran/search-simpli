#!/bin/bash
# S6-T29 Part 1: take the six timed sets of orders.txt in the order the orchestrator ruled (O, AS, AO, W, F, M), on
# the orchestrator's word, with nothing else running. A set that ends with owed runs is not retried at once; after the
# six, each set's owed runs are retaken once (run_set.sh SET FIRST_OWED), and what is refused then stays owed. The
# time the last timed run ends is written to SCRATCH/timing-done.txt. Not part of any library.
#   take_all.sh SCRATCH
set -u
S="$1"
here="$(cd "$(dirname "$0")" && pwd)"
LOG="$S/t/out/take_all.txt"
mkdir -p "$S/t/out"
owedsets=""
for set in O AS AO W F M; do
  out=$(bash "$here/run_set.sh" "$S" "$set" 2>&1 | tee -a "$LOG")
  owed=$(printf '%s\n' "$out" | sed -n 's/^set .* end .*; owed: //p')
  [ -n "$owed" ] && owedsets="$owedsets $set:${owed%% *}"
done
for so in $owedsets; do
  set="${so%%:*}"; from="${so##*:}"
  echo "retaking set $set from run $from (once)" | tee -a "$LOG"
  bash "$here/run_set.sh" "$S" "$set" "$from" 2>&1 | tee -a "$LOG" > /dev/null
done
date '+%Y-%m-%d %H:%M:%S' > "$S/timing-done.txt"
echo "timed runs done $(cat "$S/timing-done.txt")" | tee -a "$LOG"
