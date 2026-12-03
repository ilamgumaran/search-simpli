#!/bin/bash
# S6-T28 verifier, fourth pass (V2): the profile module's hostile and fuzz-style tests in safety-checked builds of
# rework 4 (4bf9cb6), where the `profile` module is compiled Debug or ReleaseSafe (the build gives it ReleaseFast
# only when the whole build is ReleaseSmall), so an integer overflow, an out-of-range index or a reached `unreachable`
# in profile.zig panics instead of passing silently.
#   bash safe_modes.sh SCRATCH REPO
# Expects SCRATCH/bin/r4-dbg and SCRATCH/bin/r4-safe (`zig build -Doptimize=Debug|ReleaseSafe` of an archive of
# 4bf9cb6 in SCRATCH/r4-src). Zig on PATH.
set -u
S=$1; R=$2
O=$S/v4/safe2
mkdir -p "$O"
unset SEARCH_SIMPLI_LIBRARY_PATH
DBG=$S/bin/r4-dbg/bin/searchd; SAFE=$S/bin/r4-safe/bin/searchd
echo "== the Debug C library of 4bf9cb6"
(cd "$S/r4-src/zig" && zig build lib -Doptimize=Debug --prefix "$S/bin/r4-dbglib" > "$O/dbglib.log" 2>&1); echo "zig build lib Debug exit $? (the iOS Debug link needs a symbol this SDK lacks; the macOS dylib is what is used)"
ls -l "$S/bin/r4-dbglib/lib/aarch64-macos/libsearch_simpli.dylib" | awk '{print "macOS Debug dylib", $5, "B"}'
LIB=$S/bin/r4-dbglib/lib/aarch64-macos/libsearch_simpli.dylib
echo "== section_attack.py (damaged sections, every checksum mended), Debug and ReleaseSafe"
python3 -I "$R/docs/evidence/s6-t28/verify2/section_attack.py" "$O/attack" "$DBG" "$SAFE" > "$O/section-attack.txt" 2>&1
echo "section_attack exit $?: $(tail -1 "$O/section-attack.txt")"
echo "== hostile_probe.py, Debug searchd and Debug library"
python3 -I "$R/docs/evidence/s6-t28/verify/hostile_probe.py" "$DBG" "$LIB" "$O/hostile" > "$O/hostile.txt" 2>&1
echo "hostile_probe exit $?: lines $(wc -l < "$O/hostile.txt" | tr -d ' '); panics $(grep -ci 'panic\|integer overflow\|reached unreachable\|index out of bounds' "$O/hostile.txt")"
for b in dbg safe; do
  bin=$DBG; [ "$b" = safe ] && bin=$SAFE
  echo "== tests/test_profile_random.py with the $b searchd"
  (cd "$R/tests" && SEARCHD_BINARY=$bin python3 -m unittest test_profile_random > "$O/random-$b.txt" 2>&1)
  echo "test_profile_random ($b) exit $?: $(grep -E '^Ran|^OK|^FAILED' "$O/random-$b.txt" | tr '\n' ' ')"
done
echo "== the first pass's vfuzz_test.zig (mutated sections, checksums fixed up) in the Debug core tests"
F=$O/vfuzz-src-whole
mkdir -p "$F"
(cd "$R" && git archive 4bf9cb6) | tar -x -C "$F"
sed -e 's/@import("profile.zig")/@import("profile")/' "$R/docs/evidence/s6-t28/verify/vfuzz_test.zig" > "$F/zig/src/core/vfuzz_test.zig"
printf '\ntest {\n    _ = @import("vfuzz_test.zig");\n}\n' >> "$F/zig/src/core/core.zig"
SEC=$(ls "$S"/v4/v2/rc/new-judged/profile-*.hybprf | head -1)
(cd "$F/zig" && VFUZZ_SECTION=$SEC VFUZZ_DATE=1 zig build test --summary all > "$O/vfuzz.txt" 2>&1)
echo "vfuzz in zig build test (Debug) exit $?: $(grep -E 'run test core|Build Summary' "$O/vfuzz.txt" | tr '\n' ' ')"
grep -E 'verifier:|error:' "$O/vfuzz.txt" | head -5
