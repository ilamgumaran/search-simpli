#!/bin/bash
# S6-T28 rework 5, rulings Y2 and Y3: build one variant of this worktree's library with its emitted assembly.
#   mkasm.sh SCRATCH NAME [OPTIMIZE]
# Copies zig/ and contracts/ to SCRATCH/rw5/NAME (which must not exist), applies NAME.py from this folder to the copy
# if there is one (e1.py, e4.py, e5.py), adds `library.getEmittedAsm()` to the copy's build.zig (the library built
# with it is byte for byte the one built without), builds the library (ReleaseSmall, or OPTIMIZE) and prints its
# size, sha256, __text and its count of OUTLINED_FUNCTION_* symbols. Zig on PATH. Then readpath.py reads the .s.
set -u
S="$1"; N="$2"; OPT=${3:-ReleaseSmall}
here="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$here/../../../.." && pwd)"
unset SEARCH_SIMPLI_LIBRARY_PATH
D=$S/rw5/$N
[ -e $D ] && { echo "$D exists"; exit 3; }
mkdir -p $D; (cd $R && tar -cf - zig/build.zig zig/src zig/include contracts) | tar -x -C $D
[ -f $here/$N.py ] && { python3 -I $here/$N.py $D || exit 4; }
python3 -I - $D/zig/build.zig <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
a='''            const install = b.addInstallArtifact(library, .{'''
b='''            if (linkage == .dynamic and spec.query.os_tag == .macos) {
                const asm_install = b.addInstallFile(library.getEmittedAsm(), "asm/libsearch_simpli.s");
                step.dependOn(&asm_install.step);
            }
            const install = b.addInstallArtifact(library, .{'''
assert s.count(a)==1; open(p,'w').write(s.replace(a,b))
PY
cd $D/zig && zig build lib -Doptimize=$OPT --cache-dir ../cache --global-cache-dir ../gcache > ../lib.log 2>&1; rc=$?
L=zig-out/lib/aarch64-macos/libsearch_simpli.dylib
echo "$N exit $rc lib $(stat -f %z $L 2>/dev/null) B sha $(shasum -a 256 $L 2>/dev/null | cut -c1-16) $(size -m $L 2>/dev/null | grep __text | xargs) outlined $(nm $L 2>/dev/null | grep -c OUTLINED_FUNCTION)"
