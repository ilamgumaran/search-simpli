#!/bin/bash
# S6-T28 verifier, second pass: the first pass's probes (docs/evidence/s6-t28/verify/), unchanged, on adf5b27's builds.
#   bash rerun_first_pass.sh SCRATCH REPO
# main = 1046936 (ReleaseSmall and Debug); r2 = adf5b27 (ReleaseSmall, Debug, and its library).
set -u
S=$1
REPO=$2
V=$REPO/docs/evidence/s6-t28/verify
O=$S/v2/rerun
mkdir -p "$O"
MAIN=$S/bin/main-rs/bin/searchd
R2=$S/bin/r2-rs/bin/searchd
R2D=$S/bin/r2-dbg/bin/searchd
LIBD=$S/bin/r2-lib-dbg/lib/aarch64-macos/libsearch_simpli.dylib
cd "$S" || exit 1
run() { echo "== $1"; shift; "$@" 2>&1; echo "   (exit $?)"; }
run "readers_probe (main, r2, judged)" python3 -I "$V/readers_probe.py" "$MAIN" "$R2" "$O/readers" "$S/corp/judged" > "$O/readers.txt"
run "incremental_probe (r2)" python3 -I "$V/incremental_probe.py" "$R2" "$O/incr" > "$O/incremental.txt"
run "incremental_probe (r2 Debug)" python3 -I "$V/incremental_probe.py" "$R2D" "$O/incr-dbg" > "$O/incremental-dbg.txt"
run "hostile_probe (r2 Debug, Debug library)" python3 -I "$V/hostile_probe.py" "$R2D" "$LIBD" "$O/hostile" > "$O/hostile.txt"
run "short_section_probe (r2 Debug, r2)" python3 -I "$V/short_section_probe.py" "$O/short" "$R2D" "$R2" > "$O/short-section.txt"
run "engine_vs_reference (r2, my 44 files)" python3 -I "$V/engine_vs_reference.py" "$R2" "$S/vf/root" "$O/vf-idx" "$S/vf/expected.json" > "$O/engine-vs-reference.txt"
run "verifier_questions (r2, judged)" python3 -I "$V/verifier_questions.py" "$R2" "$O/vf-idx" "$S/vf/root" > "$O/questions-vf.txt"
"$R2" index "$S/corp/judged" --out "$O/judged-idx" > /dev/null
run "verifier_questions (r2, judged)" python3 -I "$V/verifier_questions.py" "$R2" "$O/judged-idx" "$S/corp/judged" > "$O/questions-judged.txt"
run "schema_check (r2)" python3 -I "$V/schema_check.py" "$R2" "$O/vf-idx" "$O/judged-idx" "$S/v2/adv-idx" "$S/v2/advbig-rs" > "$O/schema.txt"
run "index_bytes (main, r2)" python3 -I "$V/index_bytes.py" "$MAIN" "$R2" "$O/ib" vf="$S/vf/root" judged="$S/corp/judged" fixtures="$S/r2-src/fixtures" tamil="$S/corp/tamil-10k" > "$O/index-bytes.txt"
run "existing_outputs (main, r2)" python3 -I "$V/existing_outputs.py" "$MAIN" "$R2" "$O/eo" judged="$S/corp/judged" vf="$S/vf/root" prose="$S/corp/prose-10k" tamil="$S/corp/tamil-10k" > "$O/existing-outputs.txt"
echo "done"
