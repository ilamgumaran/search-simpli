#!/bin/zsh
# S6-T25 verifier, second pass: what `query` prints in each of its forms, against
# the README's sentence (rework 1, finding 4), by main's and the split head's searchd.
# usage: zsh probe_s2.sh <fresh scratch dir> <main searchd> <split searchd>
# Writes nothing outside <scratch dir>; removes nothing.
set -u
W=$1; MAIN=$2; SPLIT=$3
[ -e "$W" ] && { echo "$W exists: give a fresh folder"; exit 2; }
mkdir -p "$W" && cd "$W"
mkdir docs && printf '# Alpha\nalpha beta gamma\n\n## Two\nbeta delta\n' > docs/a.md && printf 'beta in text\n' > docs/beta-notes.txt
$SPLIT index docs --out idx >/dev/null && $SPLIT index docs --out idxf --filename-index >/dev/null
for args in "query idx beta --top-k 2" "query idx beta --top-k 2 --json" \
            "query idxf beta --top-k 2" "query idxf beta --top-k 2 --json" \
            "query idxf beta --search-field both --top-k 2" "query idxf beta --search-field both --top-k 2 --json" \
            "query idxf beta --search-field filename --top-k 2" "query idxf beta --search-field filename --top-k 2 --json"; do
  echo "\$ searchd $args"
  $SPLIT ${=args} > split.out 2> split.err; rs=$?
  $MAIN ${=args} > main.out 2> main.err; rm_=$?
  cat split.out; cat split.err
  cmp -s split.out main.out && cmp -s split.err main.err && [ $rs = $rm_ ] && same=same || same=DIFFERENT
  echo "[exit $rs; stdout and stderr against main's: $same]"
  echo
done
