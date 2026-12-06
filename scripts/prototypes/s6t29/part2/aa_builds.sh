#!/bin/bash
# S6-T29 Part 2, ruling 8 (untimed): the builds of F's A/A and what they are, for docs/evidence/s6-t29/part2/aa-builds.txt.
# Not part of any library.
#   aa_builds.sh SCRATCH REPO PART1_SCRATCH
# SCRATCH/b/H-F-* were made by scripts/prototypes/s6t29/mkbuild.sh (one `git archive` of the head's tree each, its own
# local and global Zig caches, -Doptimize=ReleaseFast, mac.patch, and for the controls control=l:3008 / control=i:688;
# their one-line logs in SCRATCH/log-H-F-*.txt). Prints:
#   1. each build's line (size, sha256, __text, outlined count, build time);
#   2. cmp of the three A/A builds with one another and with the committed macOS native;
#   3. each control's __text against the A/A builds' (what its never-run blocks add);
#   4. diff -r of 28592b6's index (PART1_SCRATCH/idx/C-S) with the copy in SCRATCH/idx/C-S, and with the head's
#      ReleaseFast searchd's own index of PART1_SCRATCH/corpora (SCRATCH/idx-head2), each corpus.
set -u
S="$1"; R="$2"; P="$3"
L() { echo "$S/b/$1/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"; }
text() { size -m "$1" | awk '/Section __text/ {print $3}'; }
echo "1. builds"
for n in H-F-aa1 H-F-aa2 H-F-aa3 H-F-l3008 H-F-i688; do sed "s|$S|<scratch>|g" "$S/log-$n.txt"; done
echo
echo "2. the A/A builds, cmp"
N="$R/bindings/dart/search_simpli/native/macos-arm64/libsearch_simpli.dylib"
for a in H-F-aa2 H-F-aa3; do cmp -s "$(L H-F-aa1)" "$(L $a)" && echo "   H-F-aa1 = $a" || echo "   H-F-aa1 DIFFERS from $a"; done
cmp -s "$(L H-F-aa1)" "$N" && echo "   H-F-aa1 = the committed macOS native (0.13.1)" || echo "   H-F-aa1 DIFFERS from the committed macOS native"
echo
echo "3. the controls' __text against H-F-aa1's ($(text "$(L H-F-aa1)") B)"
for n in H-F-l3008 H-F-i688; do t=$(text "$(L $n)"); echo "   $n __text $t, +$((t - $(text "$(L H-F-aa1)"))) B"; done
echo
echo "4. indexes, diff -r"
for c in timing-10k prose-10k tamil-10k; do
  diff -r "$P/idx/C-S/$c" "$S/idx/C-S/$c" > /dev/null && a=identical || a=DIFFERS
  diff -r "$P/idx/C-S/$c" "$S/idx-head2/$c" > /dev/null && b=identical || b=DIFFERS
  echo "   $c: the copy the variants open $a; the head's ReleaseFast searchd's own index $b"
done
