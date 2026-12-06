#!/bin/bash
# S6-T29 Part 2, ruling R17: tests/test_query_latency.py (MAX_GROWTH 12.0) run under deliberate load, as ROLES'
# rule of 2026-10-08 asks of a speed test. Not part of any library.
#   load_runs.sh REPO OUT ROUNDS SECONDS BUILD_SRC DYLIB [LOADERS]
# OUT must not exist. Starts LOADERS busy loops (default one per logical core, `sysctl -n hw.ncpu`), each a Python process that spins
# for SECONDS and then exits on its own (its command line carries the literal tag s6t29-busy-loader), and one
# concurrent `zig build test -Doptimize=ReleaseFast` in BUILD_SRC/zig (a copy of the tree, with its own fresh
# caches under BUILD_SRC; its output in OUT/build.txt). Then, in the foreground, guard_runs.sh REPO OUT/runs ROUNDS
# F=DYLIB. When the runs are done it stops the loaders and the build (by the process ids it started), waits for
# them, stops any process left whose command line names BUILD_SRC (the build's own children outlive their parent),
# and records in OUT/load.txt the load before, during and after, and `pgrep -fl` for both after.
set -u
R="$1"; OUT="$2"; N="$3"; SECS="$4"; SRC="$5"; LIB="$6"; LOADERS="${7:-$(sysctl -n hw.ncpu)}"
here="$(cd "$(dirname "$0")" && pwd)"
[ -e "$OUT" ] && { echo "$OUT exists"; exit 3; }
mkdir -p "$OUT"
L="$OUT/load.txt"
cores="$(sysctl -n hw.ncpu)"
echo "start $(date '+%Y-%m-%d %H:%M:%S') load $(sysctl -n vm.loadavg) cores $cores loaders $LOADERS seconds $SECS" >> "$L"
pids=()
for _ in $(seq 1 "$LOADERS"); do
  python3 -I -c 'import sys, time
end = time.monotonic() + float(sys.argv[1])
while time.monotonic() < end:
    pass' "$SECS" s6t29-busy-loader &
  pids+=($!)
done
( cd "$SRC/zig" && ZIG_LOCAL_CACHE_DIR="$SRC/cache" ZIG_GLOBAL_CACHE_DIR="$SRC/gcache" \
    zig build test -Doptimize=ReleaseFast --summary all > "$OUT/build.txt" 2>&1; echo "build exit $?" >> "$OUT/build.txt" ) &
bpid=$!
echo "loaders ${pids[*]}; build subshell $bpid" >> "$L"
bash "$here/guard_runs.sh" "$R" "$OUT/runs" "$N" "F=$LIB"
echo "runs done $(date '+%Y-%m-%d %H:%M:%S') load $(sysctl -n vm.loadavg)" >> "$L"
echo "loaders still running: $(pgrep -f s6t29-busy-loader | wc -l | xargs) of $LOADERS" >> "$L"
kill "${pids[@]}" 2>/dev/null
pkill -P "$bpid" 2>/dev/null; kill "$bpid" 2>/dev/null
wait
pkill -f "$SRC/" 2>/dev/null
echo "stopped $(date '+%Y-%m-%d %H:%M:%S') load $(sysctl -n vm.loadavg)" >> "$L"
echo "pgrep -fl s6t29-busy-loader after: [$(pgrep -fl s6t29-busy-loader)]" >> "$L"
echo "build processes after (pgrep -fl BUILD_SRC): [$(pgrep -f "$SRC/" | xargs)]" >> "$L"
