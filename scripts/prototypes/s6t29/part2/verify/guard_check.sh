#!/bin/bash
# S6-T29 Part 2 verifier: runs tests/test_query_latency.py (as committed at the head) ROUNDS times per library,
# interleaved, and keeps each run's whole output. Untimed in the timing rule's sense (no gate, no Latin square):
# these are the test's own figures. Not part of any library. No load is added.
#   guard_check.sh REPO OUT ROUNDS NAME=DYLIB [NAME=DYLIB ...]
# DYLIB "shipped" leaves SEARCH_SIMPLI_LIBRARY_PATH unset, so the test opens the committed macOS native itself.
# Round r runs the libraries in the order given, rotated left by r - 1. OUT must not exist. Per run, one JSON line
# in OUT/runs.jsonl: round, library, start time, the load averages before, the verdict line, the test's JSON row,
# and every "AssertionError" line (which assertion failed for which query). Raw output in OUT/raw/.
set -u
R="$1"; OUT="$2"; N="$3"; shift 3
[ -e "$OUT" ] && { echo "$OUT exists"; exit 3; }
mkdir -p "$OUT/raw"
names=(); libs=()
for a in "$@"; do names+=("${a%%=*}"); libs+=("${a#*=}"); done
k=${#names[@]}
top -l 2 -o cpu -n 8 -stats command,cpu 2>/dev/null | awk '/^COMMAND/{n++} n==2' > "$OUT/top-before.txt"
for r in $(seq 1 "$N"); do
  for j in $(seq 0 $((k - 1))); do
    i=$(( (j + r - 1) % k ))
    name="${names[$i]}"; lib="${libs[$i]}"
    load="$(sysctl -n vm.loadavg | tr -d '{}' | xargs)"
    t0="$(date '+%Y-%m-%d %H:%M:%S')"
    raw="$OUT/raw/r$r-$name.txt"
    if [ "$lib" = shipped ]; then
      env -u SEARCH_SIMPLI_LIBRARY_PATH python3 -I "$R/tests/test_query_latency.py" > "$raw" 2>&1
    else
      SEARCH_SIMPLI_LIBRARY_PATH="$lib" python3 -I "$R/tests/test_query_latency.py" > "$raw" 2>&1
    fi
    python3 -I - "$r" "$name" "$t0" "$load" "$raw" >> "$OUT/runs.jsonl" <<'PY'
import json, sys
r, name, t0, load, raw = sys.argv[1:]
text = open(raw, encoding="utf-8").read().splitlines()
rows = [l for l in text if l.startswith("[{")]
verdict = [l for l in text if l.startswith("OK") or l.startswith("FAILED")]
asserts = [l.strip() for l in text if l.startswith("AssertionError")]
print(json.dumps({"round": int(r), "lib": name, "start": t0, "load": load,
                  "verdict": verdict[-1] if verdict else "", "rows": json.loads(rows[-1]) if rows else [],
                  "assertions": asserts}))
PY
    echo "round $r $name $(tail -1 "$raw") load [$load]"
  done
done
top -l 2 -o cpu -n 8 -stats command,cpu 2>/dev/null | awk '/^COMMAND/{n++} n==2' > "$OUT/top-after.txt"
echo "done $(date '+%Y-%m-%d %H:%M:%S') load $(sysctl -n vm.loadavg)" >> "$OUT/top-after.txt"
