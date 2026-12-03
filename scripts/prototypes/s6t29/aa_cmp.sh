#!/bin/bash
# S6-T29 Part 1, ruling 5: the three A/A builds of 28592b6 in S and in O (builds.sh aa: separate `git archive`s, each
# with its own local and global Zig caches) compared byte for byte, with cmp, with each other, with the timed build
# of the same mode (C-S, C-O), and in S with the committed macOS native. Not part of any library.
#   aa_cmp.sh SCRATCH REPO
set -u
S="$1"; R="$2"
L() { echo "$S/b/$1/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"; }
E() { echo "$S/b/$1/zig/zig-out/bin/searchd"; }
same() { if cmp "$2" "$3"; then echo "   $1: identical (cmp exit 0)"; else echo "   $1: DIFFER"; fi; }
for m in S O; do
  echo "== $m: C-$m-aa1, C-$m-aa2, C-$m-aa3"
  for n in "C-$m-aa1" "C-$m-aa2" "C-$m-aa3"; do
    [ -d "$S/b/$n/cache" ] && [ -d "$S/b/$n/gcache" ] && c="own caches $(basename "$S/b/$n")/cache, gcache" || c="caches: see mkbuild.sh"
    echo "   $n: dylib $(stat -f %z "$(L "$n")") B $(shasum -a 256 "$(L "$n")" | cut -c1-16), searchd $(stat -f %z "$(E "$n")") B $(shasum -a 256 "$(E "$n")" | cut -c1-16) ($c)"
  done
  same "dylib aa1 against aa2" "$(L "C-$m-aa1")" "$(L "C-$m-aa2")"
  same "dylib aa1 against aa3" "$(L "C-$m-aa1")" "$(L "C-$m-aa3")"
  same "dylib aa2 against aa3" "$(L "C-$m-aa2")" "$(L "C-$m-aa3")"
  same "dylib aa1 against C-$m" "$(L "C-$m-aa1")" "$(L "C-$m")"
  same "searchd aa1 against aa2" "$(E "C-$m-aa1")" "$(E "C-$m-aa2")"
  same "searchd aa1 against aa3" "$(E "C-$m-aa1")" "$(E "C-$m-aa3")"
  same "searchd aa1 against C-$m" "$(E "C-$m-aa1")" "$(E "C-$m")"
done
same "S: dylib aa1 against the committed macOS native" "$(L C-S-aa1)" \
  "$R/bindings/dart/search_simpli/native/macos-arm64/libsearch_simpli.dylib"
