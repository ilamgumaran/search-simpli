#!/bin/bash
# S6-T29 Part 1: lay out the folder the timed sets of ORDERS run from, and check it, before any timed run (no timing
# here). Not part of any library.
#   prepare.sh SCRATCH ORDERS [check]
# From ORDERS' `variant:NAME BUILD INDEX` lines: SCRATCH/t/libs/NAME/libsearch_simpli.dylib (a copy of
# SCRATCH/b/BUILD's) and SCRATCH/t/idx/NAME/<corpus> (a copy, `cp -R`, of SCRATCH/idx/INDEX-S/<corpus>, each variant
# its own); from `writerbin:NAME BUILD`: SCRATCH/t/bins/NAME/searchd; SCRATCH/t/queries/<corpus>.json. A part that
# exists is left as it is. Then (always) every library's and searchd's size and sha256 against the `sha:NAME PREFIX`
# lines, and with `check` every variant's answers on its own copy (scripts/prototypes/s6t9/bench.py answers, one
# call each) against the first variant of its set (`set:SET NAME...` lines).
set -u
S="$1"; ORD="$2"; CHECK="${3:-}"
here="$(cd "$(dirname "$0")" && pwd)"
unset SEARCH_SIMPLI_LIBRARY_PATH
T="$S/t"
mkdir -p "$T/libs" "$T/idx" "$T/bins" "$T/queries" "$T/answers" "$T/out"
for c in timing-10k prose-10k tamil-10k; do [ -e "$T/queries/$c.json" ] || cp "$S/queries/$c.json" "$T/queries/$c.json"; done
grep '^variant:' "$ORD" | cut -d: -f2- | while read -r name build index; do
  src="$S/b/$build/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib"
  [ -f "$src" ] || { echo "$name: $build has no macOS library yet, not laid out"; continue; }
  [ -e "$T/libs/$name" ] || { mkdir -p "$T/libs/$name" && cp "$src" "$T/libs/$name/"; }
  for c in timing-10k prose-10k tamil-10k; do
    [ -e "$T/idx/$name/$c" ] || { mkdir -p "$T/idx/$name"; cp -R "$S/idx/$index-S/$c" "$T/idx/$name/$c"; }
  done
done
grep '^writerbin:' "$ORD" | cut -d: -f2- | while read -r name build; do
  [ -e "$T/bins/$name" ] || { mkdir -p "$T/bins/$name" && cp "$S/b/$build/zig/zig-out/bin/searchd" "$T/bins/$name/"; }
done
grep '^sha:' "$ORD" | cut -d: -f2- | while read -r name want; do
  if [ -f "$T/libs/$name/libsearch_simpli.dylib" ]; then f="$T/libs/$name/libsearch_simpli.dylib"; else f="$T/bins/$name/searchd"; fi
  got=$(shasum -a 256 "$f" | cut -c1-16)
  [ "$got" = "$want" ] && v=ok || v=MISMATCH
  echo "$name $(stat -f %z "$f") B $got $v"
done
[ "$CHECK" = check ] || exit 0
grep '^set:' "$ORD" | cut -d: -f2- | while read -r set names; do
  # a set of searchd builds (W, the writer) has no library to answer with: its indexes are answers.txt's
  [ -f "$T/libs/${names%% *}/libsearch_simpli.dylib" ] || { echo "set $set: searchd builds, no answers here"; continue; }
  for name in $names; do
    for c in timing-10k prose-10k tamil-10k; do
      out="$T/answers/$name-$c.json"
      [ -e "$out" ] || python3 -I "$here/../s6t9/bench.py" answers "$T/libs/$name/libsearch_simpli.dylib" "$T/idx/$name/$c" "$T/queries/$c.json" "$out" > /dev/null
    done
  done
  python3 -I - "$T/answers" "$set" $names <<'PY'
import json, sys
from pathlib import Path
d, s, names = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
for c in ("timing-10k", "prose-10k", "tamil-10k"):
    base = json.loads((d / f"{names[0]}-{c}.json").read_text(encoding="utf-8"))["answers"]
    keys = [k for k in base if k != "status"]
    differ = {n: sum(1 for k in keys if json.loads((d / f"{n}-{c}.json").read_text(encoding="utf-8"))["answers"].get(k) != base[k]) for n in names[1:]}
    print(f"set {s} {c}: {len(keys)} answers; differing from {names[0]}: " + ", ".join(f"{n} {v}" for n, v in differ.items()))
PY
done
