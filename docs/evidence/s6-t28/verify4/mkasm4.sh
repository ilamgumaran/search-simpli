#!/bin/bash
# S6-T28 verifier, fourth pass (V4): one commit's (or one control's) macOS library with its emitted assembly, written
# independently of the builder's mkasm.sh. Copies zig/ and contracts/ of COMMIT into SCRATCH/v4/asm/NAME, applies
# make_control.py PLACE BLOCKS when given, has build.zig also install `library.getEmittedAsm()` for the macOS dylib,
# builds `zig build lib -Doptimize=ReleaseSmall` with the copy's own caches, and prints the dylib's size, sha256 and
# whether it is byte for byte REFERENCE (the committed or the timed library). Zig on PATH.
#   bash mkasm4.sh SCRATCH REPO NAME COMMIT REFERENCE [PLACE BLOCKS]
set -u
S=$1; REPO=$2; N=$3; C=$4; REF=$5
D=$S/v4/asm/$N
[ -e "$D" ] && { echo "$D exists"; exit 3; }
mkdir -p "$D"
(cd "$REPO" && git archive "$C" zig contracts) | tar -x -C "$D"
if [ $# -ge 7 ]; then python3 -I "$REPO/scripts/prototypes/s6t20/make_control.py" "$D/zig" "$6" "$7" > /dev/null || exit 4; fi
python3 -I - "$D/zig/build.zig" <<'PY'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
a = "            const install = b.addInstallArtifact(library, .{"
b = ("            if (linkage == .dynamic and spec.query.os_tag == .macos) {\n"
     "                step.dependOn(&b.addInstallFile(library.getEmittedAsm(), \"asm/libsearch_simpli.s\").step);\n"
     "            }\n" + a)
assert s.count(a) == 1, "install line not found once"
open(p, "w", encoding="utf-8").write(s.replace(a, b))
PY
unset SEARCH_SIMPLI_LIBRARY_PATH
(cd "$D/zig" && zig build lib -Doptimize=ReleaseSmall --cache-dir ../cache --global-cache-dir ../gcache > ../lib.log 2>&1)
rc=$?
L=$D/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib
same=no; cmp -s "$L" "$REF" && same=yes
echo "$N ($C) build exit $rc; dylib $(stat -f %z "$L") B sha256 $(shasum -a 256 "$L" | cut -c1-16); byte for byte the reference: $same; asm $(wc -l < "$D/zig/zig-out/asm/libsearch_simpli.s" | tr -d ' ') lines"
