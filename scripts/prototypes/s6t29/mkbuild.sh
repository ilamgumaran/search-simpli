#!/bin/bash
# S6-T29 Part 1 (ruling 2): one build of one tree in one optimize mode, in its own `git archive` with its own local
# and global Zig caches (docs/process/ROLES.md, "Plants in a scratch copy need fresh Zig caches"). Not part of any
# library or the build. Zig 0.16.0 on PATH; SEARCH_SIMPLI_LIBRARY_PATH unset.
#
#   mkbuild.sh SCRATCH NAME TREE OPTIMIZE [WHAT ...]
#
# SCRATCH/b/NAME must not exist. The archive holds TREE's zig/, contracts/ and bindings/dart/search_simpli/tool/.
# WHAT, in any order:
#   patch=FILE   apply FILE (a unified diff from the archive's root, in this folder) with `patch -p1` first;
#   asm          also emit the macOS dylib's assembly (S6-T28 rework 5's mkasm.sh edit: build.zig installs
#                library.getEmittedAsm() as zig-out/asm/libsearch_simpli.s; the dylib is byte for byte the one
#                built without it) and build only `zig build lib`;
#   natives      build the three natives with the archive's own tool/build_native.sh (SS_ANDROID_NDK must be set;
#                ZIG_LOCAL_CACHE_DIR and ZIG_GLOBAL_CACHE_DIR point at the archive's caches), with OPTIMIZE written
#                in place of its `-Doptimize=ReleaseSmall` when OPTIMIZE is not ReleaseSmall;
#   nosearchd    do not build `searchd`;
#   control=PLACE:BLOCKS[:EXTRA]  a placement control: scripts/prototypes/s6t20/make_control.py, unchanged, on the
#                archive's zig/ (after any patch), PLACE l or i, BLOCKS never-run loops (and EXTRA one-line steps);
#   zarg=ARG     pass ARG (a -D option of a patched build.zig) to every `zig build` of the archive, build_native.sh's
#                included; repeatable.
# Without `natives`, `zig build lib -Doptimize=OPTIMIZE` builds the macOS dylib (and the iOS libraries; Android only
# if SS_ANDROID_NDK is set), and `zig build -Doptimize=OPTIMIZE` builds `searchd` (zig-out/bin/searchd).
# Prints one line: the dylib's size, sha256, __text and its count of OUTLINED_FUNCTION_* symbols, and searchd's.
set -u
S="$1"; N="$2"; T="$3"; OPT="$4"; shift 4
here="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$here/../../.." && pwd)"
unset SEARCH_SIMPLI_LIBRARY_PATH
D="$S/b/$N"
[ -e "$D" ] && { echo "$D exists"; exit 3; }
asm=0; natives=0; searchd=1; zargs=()
mkdir -p "$D"
git -C "$R" archive "$T" zig contracts bindings/dart/search_simpli/tool | tar -x -C "$D" || exit 4
for w in "$@"; do
  case "$w" in
    patch=*) patch -s -p1 -d "$D" < "$here/${w#patch=}" || { echo "$N: patch ${w#patch=} failed"; exit 5; } ;;
    asm) asm=1 ;;
    natives) natives=1 ;;
    nosearchd) searchd=0 ;;
    zarg=*) zargs+=("${w#zarg=}") ;;
    control=*) IFS=: read -r cp cn ce <<< "${w#control=}"
               python3 -I "$here/../s6t20/make_control.py" "$D/zig" "$cp" "$cn" ${ce:-0} > /dev/null || { echo "$N: control failed"; exit 5; } ;;
    *) echo "unknown $w"; exit 2 ;;
  esac
done
if [ $asm = 1 ]; then
python3 -I - "$D/zig/build.zig" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
a = '''            const install = b.addInstallArtifact(library, .{'''
b = '''            if (linkage == .dynamic and spec.query.os_tag == .macos) {
                const asm_install = b.addInstallFile(library.getEmittedAsm(), "asm/libsearch_simpli.s");
                step.dependOn(&asm_install.step);
            }
            const install = b.addInstallArtifact(library, .{'''
assert s.count(a) == 1
open(p, 'w').write(s.replace(a, b))
PY
fi
export ZIG_LOCAL_CACHE_DIR="$D/cache" ZIG_GLOBAL_CACHE_DIR="$D/gcache"
cd "$D/zig" || exit 4
start=$(date +%s)
if [ $natives = 1 ]; then
  [ -n "${SS_ANDROID_NDK:-}" ] || { echo "natives need SS_ANDROID_NDK"; exit 2; }
  B="$D/bindings/dart/search_simpli/tool/build_native.sh"
  if [ "$OPT" != ReleaseSmall ]; then
    sed -i '' "s/-Doptimize=ReleaseSmall --summary all/-Doptimize=$OPT --summary all/" "$B"
    grep -q -- "-Doptimize=$OPT --summary all" "$B" || { echo "$N: build_native.sh edit failed"; exit 5; }
  fi
  if [ ${#zargs[@]} -gt 0 ]; then
    sed -i '' "s|--summary all|--summary all ${zargs[*]}|" "$B"
    grep -q -- "--summary all ${zargs[*]}" "$B" || { echo "$N: build_native.sh edit failed"; exit 5; }
  fi
  ZIG=zig bash "$B" > "$D/natives.log" 2>&1; rc=$?
else
  zig build lib -Doptimize="$OPT" ${zargs[@]+"${zargs[@]}"} --cache-dir "$D/cache" --global-cache-dir "$D/gcache" > "$D/lib.log" 2>&1; rc=$?
fi
src=0
if [ $asm = 0 ] && [ $searchd = 1 ]; then
  zig build -Doptimize="$OPT" ${zargs[@]+"${zargs[@]}"} --cache-dir "$D/cache" --global-cache-dir "$D/gcache" > "$D/searchd.log" 2>&1; src=$?
fi
L=zig-out/lib/aarch64-macos/libsearch_simpli.dylib
E=zig-out/bin/searchd
line="$N tree $T $OPT lib exit $rc $(stat -f %z $L 2>/dev/null) B sha $(shasum -a 256 $L 2>/dev/null | cut -c1-16)"
line="$line $(size -m $L 2>/dev/null | grep 'Section __text' | xargs) outlined $(nm $L 2>/dev/null | grep -c OUTLINED_FUNCTION)"
if [ -f $E ]; then line="$line searchd exit $src $(stat -f %z $E) B sha $(shasum -a 256 $E | cut -c1-16)"; fi
echo "$line ($(( $(date +%s) - start )) s)"
