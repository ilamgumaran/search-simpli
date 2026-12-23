#!/bin/bash
# S6-T28 verifier, second pass: build each mutation of mutations.py (Debug, in its own scratch archive of adf5b27)
# and see what catches it.
#   bash run_mutants.sh SCRATCH REPO
# T6 mutants: `searchd index` over four folders; an abort is the Debug cross-check (or another assert) catching it.
# Then tests/test_profile_random.py with SEARCHD_BINARY set to the mutant (the T1 test, run on a given binary).
# Revert mutants: the whole Zig Debug suite (`zig build test`), and for revert-t1 the T1 test too.
set -u
S=$1
REPO=$2
V2=$REPO/docs/evidence/s6-t28/verify2
export PATH=$HOME/development/zig/zig-0.16.0-macos-aarch64:$PATH
unset SEARCH_SIMPLI_LIBRARY_PATH SEARCH_SIMPLI_NO_ZIG
FOLDERS="$S/v2/adv $S/vf/root $S/corp/judged $S/v2/p10"
mk() {  # name -> builds $S/mut/$1/src and $S/mut/$1/bin
  mkdir -p "$S/mut/$1/src"
  (cd "$REPO" && git archive adf5b27 | tar -x -C "$S/mut/$1/src")
  python3 -I "$V2/mutations.py" "$S/mut/$1/src" "$1"
  (cd "$S/mut/$1/src/zig" && zig build --prefix "$S/mut/$1/bin" > "$S/mut/$1/build.log" 2>&1) || echo "  build failed: $(grep -m2 error "$S/mut/$1/build.log")"
}
for m in kind-fast kind-rule title-fast headings-fast shape-fast header-shared rows-fast; do
  echo "== $m"
  mk "$m"
  for f in $FOLDERS; do
    "$S/mut/$m/bin/bin/searchd" index "$f" --out "$S/mut/$m/idx-$(basename "$f")" > /dev/null 2> "$S/mut/$m/err-$(basename "$f").txt"
    rc=$?
    where=$(grep -m1 -o 'core/profile[a-z_]*\.zig:[0-9]*' "$S/mut/$m/err-$(basename "$f").txt")
    fn=$(grep -m1 -o 'in [a-zA-Z]* (searchd)' "$S/mut/$m/err-$(basename "$f").txt")
    echo "  index $(basename "$f"): exit $rc $where $fn"
  done
  (cd "$S/mut/$m/src" && SEARCHD_BINARY="$S/mut/$m/bin/bin/searchd" python3 -m unittest tests.test_profile_random > "$S/mut/$m/random.txt" 2>&1)
  echo "  test_profile_random: $(tail -1 "$S/mut/$m/random.txt") $(grep -c '^FAIL:' "$S/mut/$m/random.txt") failing tests: $(grep '^FAIL:\|^ERROR:' "$S/mut/$m/random.txt" | sed 's/ (.*//' | tr '\n' ' ')"
done
for m in revert-t1 revert-t1+revert-t1-sub revert-t3-fields revert-t3-fields+revert-t3-write revert-t3-short; do
  echo "== $m"
  mk "$m"
  if [ "${m#revert-t1}" != "$m" ]; then
    (cd "$S/mut/$m/src" && SEARCHD_BINARY="$S/mut/$m/bin/bin/searchd" python3 -m unittest tests.test_profile_random > "$S/mut/$m/random.txt" 2>&1)
    echo "  test_profile_random (Debug mutant): $(tail -1 "$S/mut/$m/random.txt"); $(grep '^FAIL:\|^ERROR:' "$S/mut/$m/random.txt" | sed 's/ (.*//' | tr '\n' ' ')"
    (cd "$S/mut/$m/src/zig" && zig build -Doptimize=ReleaseSmall --prefix "$S/mut/$m/binrs" > /dev/null 2>&1)
    (cd "$S/mut/$m/src" && SEARCHD_BINARY="$S/mut/$m/binrs/bin/searchd" python3 -m unittest tests.test_profile_random > "$S/mut/$m/random-rs.txt" 2>&1)
    echo "  test_profile_random (ReleaseSmall mutant): $(tail -1 "$S/mut/$m/random-rs.txt"); $(grep '^FAIL:\|^ERROR:' "$S/mut/$m/random-rs.txt" | sed 's/ (.*//' | tr '\n' ' ')"
  fi
  (cd "$S/mut/$m/src/zig" && zig build test --summary all > "$S/mut/$m/zigtest.txt" 2>&1)
  echo "  zig build test (Debug): exit $? $(grep -m1 'Build Summary' "$S/mut/$m/zigtest.txt")"
  grep -m6 -E '^error: .*(T3|T1|S6-T28)|FAIL|panic|failed:|refused \(' "$S/mut/$m/zigtest.txt" | cut -c1-200 | sed 's/^/    /'
done
