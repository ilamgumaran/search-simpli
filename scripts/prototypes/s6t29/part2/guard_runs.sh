#!/bin/bash
# S6-T29 Part 2, ruling 6: what tests/test_query_latency.py's 10k/1k ratio is made of, per library. Untimed in the
# timing rule's sense (no gate, no Latin square): these are the test's own measurements, taken by running the test
# file itself, unchanged, once per library per round. Not part of any library.
#   guard_runs.sh REPO OUT ROUNDS NAME=DYLIB [NAME=DYLIB ...]
# OUT must not exist. Round r runs the libraries in the order given, rotated left by (r - 1), so each library takes
# each position in turn. Each run: `python3 -I REPO/tests/test_query_latency.py` with SEARCH_SIMPLI_LIBRARY_PATH set
# to DYLIB; its JSON line (best of five p50s of 40 calls, per query, at 1k and 10k chunks) goes to OUT/NAME.jsonl
# with the round, the test's verdict, the load averages before the run, its start time, and (rework 1) the test's
# own AssertionError lines, so which assertion failed for which query is read from the test, not inferred. OUT/top.txt holds `top`'s eight busiest
# processes before the first and after the last run. Summarise with guard_summary.py OUT.
set -u
R="$1"; OUT="$2"; N="$3"; shift 3
[ -e "$OUT" ] && { echo "$OUT exists"; exit 3; }
mkdir -p "$OUT"
names=(); libs=()
for a in "$@"; do names+=("${a%%=*}"); libs+=("${a#*=}"); done
k=${#names[@]}
snap() { echo "== $1 $(date '+%Y-%m-%d %H:%M:%S') load $(sysctl -n vm.loadavg)" >> "$OUT/top.txt"
         top -l 2 -o cpu -n 8 -stats command,cpu 2>/dev/null | awk '/^COMMAND/{n++} n==2' >> "$OUT/top.txt"; }
snap before
for r in $(seq 1 "$N"); do
  for j in $(seq 0 $((k - 1))); do
    i=$(( (j + r - 1) % k ))
    load="$(sysctl -n vm.loadavg | tr -d '{}' | xargs)"
    start="$(date '+%Y-%m-%d %H:%M:%S')"
    out="$(SEARCH_SIMPLI_LIBRARY_PATH="${libs[$i]}" python3 -I "$R/tests/test_query_latency.py" 2>&1)"
    verdict="$(printf '%s\n' "$out" | grep -E '^(OK|FAILED)' | tail -1)"
    rows="$(printf '%s\n' "$out" | grep '^\[{' | tail -1)"
    fails="$(printf '%s\n' "$out" | grep '^AssertionError: ')"
    python3 -I -c 'import json, sys; print(json.dumps({"round": int(sys.argv[1]), "lib": sys.argv[2], "load": sys.argv[3], "start": sys.argv[7], "verdict": sys.argv[4], "rows": json.loads(sys.argv[5] or "[]"), "fails": [l for l in sys.argv[6].splitlines() if l]}))' \
      "$r" "${names[$i]}" "$load" "$verdict" "$rows" "$fails" "$start" >> "$OUT/${names[$i]}.jsonl"
    echo "round $r ${names[$i]} $verdict load [$load]"
  done
done
snap after
