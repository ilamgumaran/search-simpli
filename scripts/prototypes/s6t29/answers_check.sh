#!/bin/bash
# S6-T29 Part 1, ruling 4 (answers), untimed: for each tree (A 1046936, B bf54bd3, C 28592b6) and mode (S, F, M,
# O), that build's searchd indexes the three 10k corpora (`index <corpus> --out <idx> --filename-index`), and that
# build's library answers every query under content, filename and both and every find on its own index
# (scripts/prototypes/s6t9/bench.py answers: one call each, no timing). Then answers_compare.py compares index files
# byte for byte across the modes of each tree (and two indexings by the same build, to tell build-time fields from
# code), and every answer across modes and trees. Builds from builds.sh (`timed` group); corpora and queries as
# S6-T28's orders (scripts/gen_*corpus.py with 10000 files and defaults; bench.py queries). Not part of any library.
#   answers_check.sh SCRATCH OUTDIR
# SCRATCH/corpora/<corpus>, SCRATCH/queries/<corpus>.json; writes SCRATCH/idx/<build>/<corpus>,
# SCRATCH/answers/<build>-<corpus>.json and OUTDIR/answers.txt.
set -u
S="$1"; O="$2"
here="$(cd "$(dirname "$0")" && pwd)"
unset SEARCH_SIMPLI_LIBRARY_PATH
mkdir -p "$S/idx" "$S/answers" "$O"
for b in A-S B-S C-S A-F B-F C-F A-M B-M C-M A-O B-O C-O C-S-again; do
  bin=${b%-again}
  for c in timing-10k prose-10k tamil-10k; do
    [ -e "$S/idx/$b/$c" ] && continue
    mkdir -p "$S/idx/$b"
    "$S/b/$bin/zig/zig-out/bin/searchd" index "$S/corpora/$c" --out "$S/idx/$b/$c" --filename-index > /dev/null || { echo "index $b $c failed"; exit 1; }
    [ "$b" = "$bin" ] || continue
    python3 -I "$here/../s6t9/bench.py" answers "$S/b/$b/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib" \
      "$S/idx/$b/$c" "$S/queries/$c.json" "$S/answers/$b-$c.json" > /dev/null || { echo "answers $b $c failed"; exit 1; }
  done
done
python3 -I "$here/answers_compare.py" "$S" | tee "$O/answers.txt"
