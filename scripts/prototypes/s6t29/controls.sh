#!/bin/bash
# S6-T29 Part 1: the size controls of the timed sets, against what each was sized to. Not part of any library.
#   controls.sh SCRATCH
# Method (S6-T20's make_control.py, unchanged; S6-T28's sizing): in each mode, 1,000 never-run blocks at place l
# (snapshot_open.loadEngine, every open) and at place i (indexer.walkAndApply, the writer) are built on A to give
# the __text a block adds there (the *-pl1000 and *-pi1000 builds); a pair's control is A plus the number of blocks
# that adds the head's __text delta over A in that mode (B's and C's; in F they are one binary), built once more where
# the first try missed by more than about 200 B. The A/A controls are 28592b6 plus never-run blocks: in S the counts
# S6-T28 used (1,279 and 1,303), in O the counts of O's pair with C
# (as finally sized). Every control is the macOS dylib only
# (mac.patch, which changes no byte of the dylib: the *-mac builds against their plain builds, cmp).
set -u
S="$1"
L() { echo "$S/b/$1/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"; }
text() { size -m "$(L "$1")" | awk '/Section __text/ {print $3}'; }
echo "1. mac.patch changes no byte of the macOS dylib"
for p in A-F A-M A-O C-S; do
  cmp -s "$(L $p)" "$(L $p-mac)" && echo "   $p-mac = $p (cmp)" || echo "   $p-mac DIFFERS from $p"
done
echo
echo "2. bytes of __text a block adds, per mode and place (1,000 blocks on A)"
for m in F M O; do
  for p in l i; do
    t=$(text A-$m-p${p}1000); b=$(text A-$m)
    echo "   $m place $p: A-$m $b, A-$m-p${p}1000 $t: $(python3 -I -c "print(f'{($t - $b) / 1000:.1f}')") B a block"
  done
done
echo
echo "3. the controls (target: the head's __text over the base build; miss = delta - target)"
printf '   %-12s %-6s %-5s %6s %10s %10s %8s %8s  %s\n' control base place blocks __text delta target miss sha256
row() {  # row NAME BASE PLACE BLOCKS TARGET_BUILD|- [note]
  local n="$1" base="$2" place="$3" blocks="$4" head="$5"; shift 5
  local t b d tgt miss
  t=$(text "$n"); b=$(text "$base"); d=$((t - b))
  if [ "$head" = - ]; then tgt="-"; miss="-"; else tgt=$(( $(text "$head") - b )); miss=$((d - tgt)); fi
  printf '   %-12s %-6s %-5s %6s %10s %10s %8s %8s  %s %s\n' "$n" "$base" "$place" "$blocks" "$t" "$d" "$tgt" "$miss" \
    "$(shasum -a 256 "$(L "$n")" | cut -c1-16)" "$*"
}
while read -r n base place blocks head note; do
  [ -n "$n" ] || continue
  if [ -f "$(L "$n")" ]; then row "$n" "$base" "$place" "$blocks" "$head" $note; else echo "   $n: not built"; fi
done <<'EOF'
A-F-l3074  A-F l 3074 C-F first try, not used
A-F-l3008  A-F l 3008 C-F
A-F-ci     A-F i 688  C-F head C-F (= B-F)
A-M-l2625  A-M l 2625 B-M first try, not used
A-M-l2577  A-M l 2577 B-M
A-M-ciB    A-M i 2938 B-M first try, not used
A-M-i2717  A-M i 2717 B-M
A-M-l3046  A-M l 3046 C-M first try, not used
A-M-l2981  A-M l 2981 C-M
A-M-i3134  A-M i 3134 C-M
A-O-l1398  A-O l 1398 B-O first try, not used
A-O-i1404  A-O i 1404 B-O first try, not used
A-O-l1388  A-O l 1388 B-O
A-O-i1393  A-O i 1393 B-O
A-O-l1504  A-O l 1504 C-O first try, not used
A-O-i1510  A-O i 1510 C-O first try, not used
A-O-l1492  A-O l 1492 C-O
A-O-i1498  A-O i 1498 C-O
C-S-l1279  C-S l 1279 - A/A in S (S6-T28's count)
C-S-i1303  C-S i 1303 - A/A in S (S6-T28's count)
C-O-i1510  C-O i 1510 - first count, not used
C-O-l1492  C-O l 1492 - A/A in O (O's C count)
C-O-i1498  C-O i 1498 - A/A in O (O's C count)
EOF
echo "   (C-O-l1504, the first count's A/A control at l, was stopped before it finished once the count was redone: not used.)"
echo "   (A-F-l3014 and A-M-l2988, second tries started from the l rate at 2,625 blocks before the first tries ended,"
echo "    were stopped before they finished once the first tries gave the rate at their own counts: not used.)"
