#!/bin/bash
# S6-T28 verifier, third pass (point 4): the first and second passes' probes, unchanged, on rework 3 (138e57d).
#   bash rerun_probes.sh SCRATCH REPO
# main = 1046936; r3 = 138e57d (ReleaseSmall, Debug, and its shipped macOS library).
set -u
S=$1
REPO=$2
V=$REPO/docs/evidence/s6-t28/verify
V2=$REPO/docs/evidence/s6-t28/verify2
O=$S/v3/rerun
mkdir -p "$O"
MAIN=$S/bin/main-rs/bin/searchd
MAIND=$S/bin/main-dbg/bin/searchd
R3=$S/bin/r3-rs/bin/searchd
R3D=$S/bin/r3-dbg/bin/searchd
LIB=$S/r3-src/bindings/dart/search_simpli/native/macos-arm64/libsearch_simpli.dylib
cd "$S" || exit 1
run() { local out=$1; shift; echo "== $*" > "$out"; "$@" >> "$out" 2>&1; echo "   (exit $?)" >> "$out"; echo "$(basename "$out"): exit $(tail -1 "$out")"; }
run "$O/section-attack.txt" python3 -I -u "$V2/section_attack.py" "$O/sec" "$R3D" "$R3"
run "$O/confirm-defects.txt" python3 -I "$V/confirm_defects.py" "$MAIN" "$MAIND" "$R3" "$R3D" "$O/confirm"
run "$O/short-section.txt" python3 -I "$V/short_section_probe.py" "$O/short" "$R3D" "$R3"
run "$O/hostile.txt" python3 -I "$V/hostile_probe.py" "$R3D" "$LIB" "$O/hostile"
run "$O/readers.txt" python3 -I "$V/readers_probe.py" "$MAIN" "$R3" "$O/readers" "$S/corp/judged"
run "$O/incremental.txt" python3 -I "$V/incremental_probe.py" "$R3" "$O/incr"
run "$O/incremental-dbg.txt" python3 -I "$V/incremental_probe.py" "$R3D" "$O/incr-dbg"
run "$O/engine-vs-reference.txt" python3 -I "$V/engine_vs_reference.py" "$R3" "$S/vf/root" "$O/vf-idx" "$S/vf/expected.json"
run "$O/adversarial-engine-vs-reference.txt" python3 -I "$V/engine_vs_reference.py" "$R3" "$S/v2/adv" "$O/adv-idx"
run "$O/mtime-bounds.txt" python3 -I "$V2/mtime_bounds.py" "$O/mtb" "$R3D" "$R3"
run "$O/old-layout.txt" python3 -I "$V2/old_layout.py" "$S/bin/head-rs/bin/searchd" "$R3" "$O/oldlayout"
run "$O/schema.txt" python3 -I "$V/schema_check.py" "$R3" "$O/vf-idx" "$O/adv-idx"
run "$O/existing-outputs.txt" python3 -I "$V/existing_outputs.py" "$MAIN" "$R3" "$O/eo" judged="$S/corp/judged" vf="$S/vf/root" tamil="$S/corp/tamil-10k"
echo done
