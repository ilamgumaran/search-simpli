#!/bin/bash
# S6-T28 rework 5, rulings Y1 and Y4: one gated diagnostic experiment, outside the rule of 2026-11-17.
#   diag.sh SCRATCH NAME LIBRARY
# Four variants, each opening its own copy (cp -c -R) of main's index of the three 10k corpora: main, main2 and head
# (SCRATCH/p2run/t/libs/<v>/libsearch_simpli.dylib, as the timing orders name them) and NAME (LIBRARY). Three runs of
# S6-T14's run_timing.sh (its gate before every process, unchanged), builds rotated left by (r - 1) and corpora by
# (r - 1) mod 3, in SCRATCH/rw5/diag-NAME (which must not exist); then fixed_set5.py on the rows.
set -u
S="$1"; name="$2"; lib="$3"
here="$(cd "$(dirname "$0")" && pwd)"
T="$S/p2run/t"; D="$S/rw5/diag-$name"
[ -e "$D" ] && { echo "$D exists"; exit 3; }
mkdir -p "$D"
for v in main main2 head "$name"; do
  mkdir -p "$D/libs/$v" "$D/idx/$v"
  if [ "$v" = "$name" ]; then cp "$lib" "$D/libs/$v/"; else cp "$T/libs/$v/libsearch_simpli.dylib" "$D/libs/$v/"; fi
  for c in timing-10k prose-10k tamil-10k; do cp -c -R "$T/idx/main/$c" "$D/idx/$v/$c"; done
done
{
  echo "run1:main main2 head $name"; echo "corpora1:prose-10k timing-10k tamil-10k"
  echo "run2:main2 head $name main"; echo "corpora2:timing-10k tamil-10k prose-10k"
  echo "run3:head $name main main2"; echo "corpora3:tamil-10k prose-10k timing-10k"
} > "$D/orders.txt"
echo "diag $name lib $(shasum -a 256 "$lib" | cut -c1-16) $(size -m "$lib" | grep __text | xargs) start $(date '+%H:%M:%S')"
for r in 1 2 3; do
  bash "$here/../../s6t14/run_timing.sh" $r "$D/orders.txt" "$D/libs" "$D/idx" "$T/queries" "$D" > "$D/run$r.log"
  rc=$?; tail -1 "$D/run$r.log"; [ $rc = 0 ] || exit 1
done
echo "gates: $(grep -c 'gate PASS' "$D/gates.txt") passed, $(grep -vc 'gate PASS' "$D/gates.txt") refused; end $(date '+%H:%M:%S')"
python3 -I "$here/fixed_set5.py" "$name" "$D"/query-run*.jsonl
