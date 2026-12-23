#!/bin/bash
# S6-T29 Part 1, ruling 4 (stability): per mode, the read path of 1046936 (A) against bf54bd3 (B) and against
# 28592b6 (C), with S6-T28 rework 5's comparison unchanged (scripts/prototypes/s6t28/rework5/readpath.py: the
# functions reachable from the seven calls the bench makes, instructions compared apart from addresses), and the
# count of OUTLINED_FUNCTION_* symbols in each dylib (nm). Builds from builds.sh's `asm` group. Not part of any
# library.
#   stability.sh SCRATCH OUTDIR
# Writes OUTDIR/rp-<mode>-A-<B|C>.txt (readpath.py's full output) and prints the table.
set -u
S="$1"; O="$2"
here="$(cd "$(dirname "$0")" && pwd)"
RP="$here/../s6t28/rework5/readpath.py"
asm() { if [ -f "$S/b/$1/zig/zig-out/asm/libsearch_simpli.s" ]; then echo "$S/b/$1/zig/zig-out/asm/libsearch_simpli.s"; else echo "$S/b/$1/cache/tmp/search_simpli.s"; fi; }
lib() { echo "$S/b/$1/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"; }
# read-path functions with at least one outlined call, in the second build of a readpath.py output
calls() { awk 'NR > 2 && $1 != "only" {n += ($4 + 0 > 0)} END {print n + 0}' "$1"; }
echo "mode  pair  read path A/other  same  constants  code  only A/other  outlined fns A/B/C  read-path fns calling one (other)"
for m in S F M O; do
  for t in B C; do
    out="$O/rp-$m-A-$t.txt"
    python3 -I "$RP" "$(asm A-$m-asm)" "$(asm $t-$m-asm)" > "$out"
    h=$(head -1 "$out")
    read -r na nb same cons code oa ob <<< "$(echo "$h" | sed -E 's/read path: main ([0-9]+) functions, other ([0-9]+); same ([0-9]+), constants ([0-9]+), code ([0-9]+), only main ([0-9]+), only other ([0-9]+)/\1 \2 \3 \4 \5 \6 \7/')"
    oc="$(nm "$(lib A-$m-asm)" | grep -c OUTLINED_FUNCTION)/$(nm "$(lib B-$m-asm)" | grep -c OUTLINED_FUNCTION)/$(nm "$(lib C-$m-asm)" | grep -c OUTLINED_FUNCTION)"
    echo "$m     A-$t   $na/$nb  $same  $cons  $code  $oa/$ob  $oc  $(calls "$out")"
  done
done
