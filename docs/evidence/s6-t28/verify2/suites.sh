#!/bin/bash
# S6-T28 verifier, second pass: every suite on an untouched `git archive adf5b27` (the worktree gets no build output).
#   bash suites.sh SRC LOGS
unset SEARCH_SIMPLI_LIBRARY_PATH SEARCH_SIMPLI_NO_ZIG SEARCHD_BINARY
export PATH=$HOME/development/flutter/bin:$HOME/development/zig/zig-0.16.0-macos-aarch64:$PATH
R=$1
L=$2
mkdir -p "$L"
echo "start $(date +%H:%M:%S)"
cd "$R/zig" && zig build test --summary all > "$L/zig-debug.log" 2>&1; echo "zig debug exit $? $(date +%H:%M:%S)"
cd "$R/zig" && zig build test -Doptimize=ReleaseSmall --summary all > "$L/zig-rs.log" 2>&1; echo "zig releasesmall exit $? $(date +%H:%M:%S)"
cd "$R/zig" && zig build test-abi --summary all > "$L/abi.log" 2>&1; echo "test-abi exit $? $(date +%H:%M:%S)"
cd "$R/bindings/dart/search_simpli" && dart pub get > "$L/pubget.log" 2>&1 && dart test > "$L/dart.log" 2>&1; echo "dart test exit $? $(date +%H:%M:%S)"
cd "$R/bindings/dart/search_simpli" && dart analyze lib test > "$L/dart-analyze.log" 2>&1; echo "dart analyze lib test exit $? $(date +%H:%M:%S)"
cd "$R" && env -u SEARCH_SIMPLI_NO_ZIG -u SEARCHD_BINARY python3 -m unittest discover -s tests > "$L/py-zig.log" 2>&1; echo "python with zig exit $? $(date +%H:%M:%S)"
cd "$R" && SEARCH_SIMPLI_NO_ZIG=1 python3 -m unittest discover -s tests > "$L/py-nozig.log" 2>&1; echo "python without zig exit $? $(date +%H:%M:%S)"
echo "end $(date +%H:%M:%S)"
