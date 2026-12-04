#!/bin/bash
# S6-T29 Part 1: one line per build in SCRATCH/b (builds.sh's names): its macOS dylib's size, __text, outlined
# functions (OUTLINED_FUNCTION_* symbols) and sha256, and its searchd's size and sha256 where it has one. Not part
# of any library.
#   list_builds.sh SCRATCH [NAME ...]      (no NAME: every build)
set -u
S="$1"; shift
names=("$@")
[ ${#names[@]} -gt 0 ] || names=($(ls "$S/b"))
printf '%-12s %9s %9s %8s  %-16s  %s\n' build size __text outlined sha256 searchd
for n in "${names[@]}"; do
  L="$S/b/$n/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"
  [ -f "$L" ] || { printf '%-12s (no macOS dylib)\n' "$n"; continue; }
  d=""
  E="$S/b/$n/zig/zig-out/bin/searchd"
  [ -f "$E" ] && d="$(stat -f %z "$E") B $(shasum -a 256 "$E" | cut -c1-16)"
  printf '%-12s %9s %9s %8s  %-16s  %s\n' "$n" "$(stat -f %z "$L")" "$(size -m "$L" | awk '/Section __text/ {print $3}')" \
    "$(nm "$L" | grep -c OUTLINED_FUNCTION)" "$(shasum -a 256 "$L" | cut -c1-16)" "$d"
done
