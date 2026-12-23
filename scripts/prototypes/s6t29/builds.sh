#!/bin/bash
# S6-T29 Part 1: every build of rulings 2 to 5, by name, through mkbuild.sh (one `git archive` each, its own caches).
# Not part of any library. Zig 0.16.0 on PATH; SEARCH_SIMPLI_LIBRARY_PATH unset; SS_ANDROID_NDK set to the Android
# NDK r28c root for the `natives` builds (the NDK build_native.sh names).
#   builds.sh SCRATCH GROUP
# A build that already exists is skipped (mkbuild.sh refuses it). Names: <tree>-<mode>[-<what>], tree A = 1046936
# (before S6-T28), B = bf54bd3 (S6-T28 before rework 4), C = 28592b6 (main); modes:
#   S  as each tree builds today: -Doptimize=ReleaseSmall
#   F  the whole library ReleaseFast: -Doptimize=ReleaseFast, f.patch (stripped, as ReleaseSmall is by default)
#   M  mixed: -Doptimize=ReleaseSmall, m-<tree>.patch (make_m.py: the read path's files and the root ReleaseFast)
#   O  ReleaseSmall without the machine outliner: -Doptimize=ReleaseSmall, o.patch, -Dbitcode and the flags in
#      $OFLAGS with clang's -mno-outline (the unoptimized bitcode compiled again by Zig's clang through LLVM's Oz
#      pipeline, as Zig's ReleaseSmall does, with the outliner off)
#   Sr the same route as O without -mno-outline (a check of the route, never a candidate)
# GROUP:
#   asm    the macOS dylib with its assembly, every tree in every mode (the stability table)
#   timed  the libraries and searchd the timed sets name: per mode F, M, O: A (main), A2 (main2), B, C; C's three
#          natives (S's are the committed natives, rebuilt as C-S)
#   aa     ruling 5: three builds of C from separate archives (with mac.patch: `zig build lib` makes the macOS dylib
#          alone, byte for byte as without it; cmp against C-S and C-O), in S and in O (the candidate the untimed evidence
#          points to; docs/tasks/S6-T29.md, Report (Part 1, before timing))
#   one NAME TREE MODE [WHAT ...]   one build (the placement controls and their sizing probes: WHAT control=P:N,
#          and patch=mac.patch, which changes no byte of the dylib (cmp in every mode, controls.txt);
#          the list of every control built is in docs/evidence/s6-t29/controls.txt)
set -u
S="$1"; G="$2"
here="$(cd "$(dirname "$0")" && pwd)"
MK="$here/mkbuild.sh"
OBASE=(zarg=-Dbitcode=true zarg=-Dbcflag=-Oz zarg=-Dbcflag=-fvectorize zarg=-Dbcflag=-fslp-vectorize
       zarg=-Dbcflag=-funroll-loops zarg=-Dbcflag=-Xclang zarg=-Dbcflag=-fmerge-functions)
OFLAGS=("${OBASE[@]}" zarg=-Dbcflag=-mno-outline)
tree() { case "$1" in A) echo 1046936 ;; B) echo bf54bd3 ;; C) echo 28592b6 ;; esac; }
mode() {  # mode tree -> optimize and WHATs
  case "$1" in
    S) echo ReleaseSmall ;;
    F) echo ReleaseFast patch=f.patch ;;
    M) echo ReleaseSmall patch=m-$(tree "$2").patch ;;
    O) echo ReleaseSmall patch=o.patch "${OFLAGS[@]}" ;;
    Sr) echo ReleaseSmall patch=o.patch "${OBASE[@]}" ;;
  esac
}
one() {  # one NAME TREE MODE [WHAT ...]
  local n="$1" t="$2" m="$3"; shift 3
  [ -e "$S/b/$n" ] && { echo "$n exists, skipped"; return 0; }
  # shellcheck disable=SC2046
  bash "$MK" "$S" "$n" "$(tree "$t")" $(mode "$m" "$t") "$@"
}
case "$G" in
  asm)
    for t in A B C; do
      one "$t-S-asm" "$t" S asm & one "$t-F-asm" "$t" F asm & one "$t-M-asm" "$t" M asm &
      one "$t-O-asm" "$t" O nosearchd zarg=-Dbcasm=true & wait
    done
    one C-Sr-asm C Sr nosearchd zarg=-Dbcasm=true ;;
  timed)
    one A-S A S & one B-S B S & one C-S C S natives & wait
    for m in F M O; do
      one "A-$m" A "$m" & one "A-$m-2" A "$m" & one "B-$m" B "$m" & one "C-$m" C "$m" natives & wait
    done ;;
  aa)
    for m in S O; do
      one "C-$m-aa1" C "$m" patch=mac.patch & one "C-$m-aa2" C "$m" patch=mac.patch & one "C-$m-aa3" C "$m" patch=mac.patch & wait
    done ;;
  one)
    shift 2; one "$@" ;;
  *) echo "unknown group $G"; exit 2 ;;
esac
