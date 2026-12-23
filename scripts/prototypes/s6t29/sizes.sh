#!/bin/bash
# S6-T29 Part 1, ruling 4 (size, and what check_native.sh asks): for 28592b6's three natives in each mode (the
# `natives` builds of builds.sh: C-S, C-F, C-M, C-O, each built by its archive's own tool/build_native.sh), the file
# sizes and __text (macOS dylib and iOS framework binary: size -m; Android .so: the .text section, llvm-objdump -h),
# their sha256, each against the committed natives, and the archive's own tool/check_native.sh run on the archive's
# natives. Also every tree's macOS dylib in every mode (the `timed` builds). Not part of any library.
#   sizes.sh SCRATCH REPO
set -u
S="$1"; R="$2"
text_macho() { size -m "$1" | awk '/Section __text/ {print $3}'; }
text_elf() { python3 -I - "$1" <<'PY'
import subprocess, sys
out = subprocess.run(["objdump", "-h", sys.argv[1]], capture_output=True, text=True, check=True).stdout
for line in out.splitlines():
    f = line.split()
    if len(f) > 2 and f[1] == ".text":
        print(int(f[2], 16))
PY
}
sha() { shasum -a 256 "$1" | cut -c1-16; }
N="bindings/dart/search_simpli/native"
echo "28592b6's natives per mode (bytes; delta against the committed natives)"
printf '%-6s %-28s %10s %10s %10s %10s  %s\n' mode native size delta __text delta sha256
for m in committed S F M O; do
  if [ $m = committed ]; then d="$R/$N"; else d="$S/b/C-$m/$N"; fi
  for spec in "macOS dylib:macos-arm64/libsearch_simpli.dylib:macho" "iOS framework binary:ios-arm64/search_simpli.framework/search_simpli:macho" "Android .so:android-arm64/libsearch_simpli.so:elf"; do
    label="${spec%%:*}"; rest="${spec#*:}"; f="${rest%%:*}"; kind="${rest#*:}"
    size=$(stat -f %z "$d/$f"); base=$(stat -f %z "$R/$N/$f")
    if [ $kind = macho ]; then t=$(text_macho "$d/$f"); bt=$(text_macho "$R/$N/$f"); else t=$(text_elf "$d/$f"); bt=$(text_elf "$R/$N/$f"); fi
    printf '%-6s %-28s %10s %+10d %10s %+10d  %s\n' "$m" "$label" "$size" $((size - base)) "$t" $((t - bt)) "$(sha "$d/$f")"
  done
done
echo
echo "check_native.sh, each archive's own copy on that archive's natives"
for m in S F M O; do
  out=$(bash "$S/b/C-$m/bindings/dart/search_simpli/tool/check_native.sh" 2>&1); rc=$?
  echo "C-$m: exit $rc"
  echo "$out" | sed 's/^/    /'
done
echo
echo "every tree's macOS dylib in every mode (timed builds; main2 = A-<mode>-2)"
printf '%-8s %10s %10s %9s  %s\n' build size __text outlined sha256
for b in A-S B-S C-S A-F A-F-2 B-F C-F A-M A-M-2 B-M C-M A-O A-O-2 B-O C-O; do
  L="$S/b/$b/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"
  printf '%-8s %10s %10s %9s  %s   searchd %s B %s\n' "$b" "$(stat -f %z "$L")" "$(text_macho "$L")" "$(nm "$L" | grep -c OUTLINED_FUNCTION)" "$(sha "$L")" "$(stat -f %z "$S/b/$b/zig/zig-out/bin/searchd")" "$(sha "$S/b/$b/zig/zig-out/bin/searchd")"
done
echo
echo "compressed (zlib level 6, zip's default deflate: what an .ipa, or an .apk storing the .so compressed, carries)"
python3 -I - "$S" "$R" <<'PY'
import sys, zlib
from pathlib import Path
s, r = Path(sys.argv[1]), Path(sys.argv[2])
n = "bindings/dart/search_simpli/native"
files = {"macOS dylib": "macos-arm64/libsearch_simpli.dylib", "iOS framework binary": "ios-arm64/search_simpli.framework/search_simpli",
         "Android .so": "android-arm64/libsearch_simpli.so"}
base = {k: len(zlib.compress((r / n / f).read_bytes(), 6)) for k, f in files.items()}
for m in ["committed", "S", "F", "M", "O"]:
    d = r / n if m == "committed" else s / "b" / f"C-{m}" / n
    print(f"{m:10}" + "".join(f"  {k}: {len(zlib.compress((d / f).read_bytes(), 6)):,} B ({len(zlib.compress((d / f).read_bytes(), 6)) - base[k]:+,})" for k, f in files.items()))
PY
