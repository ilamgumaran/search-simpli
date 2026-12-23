#!/bin/bash
# S6-T29 rework 2 (V9): the suites on F's binaries, untimed. F = 28592b6 with f.patch, built ReleaseFast
# (<scratch>/b/C-F, a builds.sh archive). Not part of any library; nothing that ships changes.
#   DART=<the SDK's dart> f_suites.sh REPO SCRATCH WORK      (WORK must not exist; Zig 0.16.0 on PATH)
# 1. `zig build test -Doptimize=ReleaseFast --summary all` and `zig build test-abi -Doptimize=ReleaseFast` in a
#    full `git archive 28592b6` with f.patch applied (WORK-full): Zig builds these directly in the shipped mode, so
#    they test the code F would ship. (Not in builds.sh's archive: it holds only zig/, bindings/ and contracts/,
#    and the tests that read the repository's fixtures fail there, 93 of 680, for want of the files.)
# 2. suites_on_built.sh on C-F: Python (library and SEARCHD_BINARY at F's), Dart (library at F's), the ABI
#    harness linked to F's dylib.
# 3. searchd_dependence.sh with F's searchd.
set -u
R="$1"; S="$2"; W="$3"
here="$(cd "$(dirname "$0")" && pwd)"
B="$S/b/C-F"
FULL="$W-full"
[ -e "$FULL" ] && { echo "$FULL exists"; exit 3; }
mkdir -p "$FULL" && git -C "$R" archive 28592b6 | tar -x -C "$FULL" && (cd "$FULL" && patch -s -p1 < "$here/../f.patch") || exit 3
echo "== zig build test / test-abi, ReleaseFast, in a full archive of 28592b6 with f.patch"
(cd "$FULL/zig" && zig build test -Doptimize=ReleaseFast --summary all --cache-dir "$B/cache" --global-cache-dir "$B/gcache" > "$W-zig-test.txt" 2>&1; echo "zig build test exit $?")
grep -E "^Build Summary" "$W-zig-test.txt"
(cd "$FULL/zig" && zig build test-abi -Doptimize=ReleaseFast --cache-dir "$B/cache" --global-cache-dir "$B/gcache" > "$W-zig-test-abi.txt" 2>&1; echo "zig build test-abi exit $?")
grep -E "checks passed|FAIL" "$W-zig-test-abi.txt"
echo "== suites_on_built.sh, C-F"
bash "$here/suites_on_built.sh" "$R" "$B" "$W"
echo "== searchd_dependence.sh, F's searchd"
bash "$here/searchd_dependence.sh" "$R" "$W/lib/searchd"
