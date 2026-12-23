#!/bin/bash
# S6-T29 Part 2 verifier: the Zig suites of one commit, from a git archive with its own caches. Not part of any
# library. Untimed.
#   zig_suites.sh REPO COMMIT DIR RELEASE_MODE
# DIR must not exist. Extracts `git archive COMMIT` into DIR/tree, then runs, in DIR/tree, with the global and local
# Zig caches under DIR:
#   python3 -I scripts/check_test_counts.py --run                          > DIR/ctc-debug.txt
#   python3 -I scripts/check_test_counts.py --run -- -Doptimize=MODE       > DIR/ctc-MODE.txt
#   (zig/) zig build test-abi --summary all                                > DIR/abi-debug.txt
#   (zig/) zig build test-abi -Doptimize=MODE --summary all                > DIR/abi-MODE.txt
# and appends each command's exit code and start and end times to DIR/exits.txt.
set -u
R="$1"; C="$2"; D="$3"; M="$4"
[ -e "$D" ] && { echo "$D exists"; exit 3; }
mkdir -p "$D/tree"
git -C "$R" archive "$C" | tar -x -C "$D/tree"
export ZIG_GLOBAL_CACHE_DIR="$D/gcache" ZIG_LOCAL_CACHE_DIR="$D/cache"
run() { local out="$1"; shift; local t0; t0="$(date '+%H:%M:%S')"; "$@" > "$D/$out" 2>&1; local e=$?
        echo "$out exit $e $t0-$(date '+%H:%M:%S') load $(sysctl -n vm.loadavg)" >> "$D/exits.txt"; }
cd "$D/tree"
echo "commit $C mode $M start $(date '+%Y-%m-%d %H:%M:%S') load $(sysctl -n vm.loadavg)" >> "$D/exits.txt"
run ctc-debug.txt python3 -I scripts/check_test_counts.py --run
run "ctc-$M.txt" python3 -I scripts/check_test_counts.py --run -- "-Doptimize=$M"
cd zig
run abi-debug.txt zig build test-abi --summary all
run "abi-$M.txt" zig build test-abi "-Doptimize=$M" --summary all
