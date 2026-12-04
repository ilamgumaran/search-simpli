#!/bin/bash
# S6-T29 rework 1 (V4): run what the repository's suites can run against a prebuilt library and searchd (here
# 28592b6 built the O way, <scratch>/b/C-O), without changing anything that ships. Not part of any library.
#   DART=<the SDK's dart> suites_on_built.sh REPO BUILD_DIR WORK   (BUILD_DIR: a builds.sh build; WORK must not exist;
#   Zig 0.16.0 on PATH)
# 1. Python: python3 -m unittest discover -s tests with SEARCH_SIMPLI_LIBRARY_PATH and SEARCHD_BINARY set to copies
#    in WORK/lib; this folder's sitecustomize.py (on PYTHONPATH) records, at each Python process's exit, which
#    search_simpli images it had loaded and their sha256 (WORK/loaded-python.txt). (Rework 2, V7: the one process
#    that loads the library is the unittest runner, where every test runs; the others are Python child processes.
#    searchd is not Python, so the hook cannot see it: SEARCHD_BINARY is what ties the tests to it, and
#    searchd_dependence.sh counts the tests that depend on it.)
# 2. Dart: the SDK's own dart (not flutter/bin/dart, a shell script, whose shell drops DYLD_* variables) runs
#    `dart test` with SEARCH_SIMPLI_LIBRARY_PATH set; then one library test file again with DYLD_PRINT_LIBRARIES=1,
#    which lists the library image dyld loaded. (The whole suite under DYLD_PRINT_LIBRARIES times out: every child
#    process, `zig build` included, prints its images.) Only the library is the given build's: parity_test.dart
#    and conformance_test.dart build a Debug searchd from source, and old_library_test.dart builds its own library.
# 3. ABI: zig/tests/abi_test.c compiled with zig cc and linked against the prebuilt dylib (rpath to WORK/lib), run
#    under DYLD_PRINT_LIBRARIES=1. `zig build test-abi` itself links a static library it compiles through Zig's own
#    pipeline, so it cannot test a prebuilt library.
set -u
R="$1"; B="$2"; W="$3"
here="$(cd "$(dirname "$0")" && pwd)"
[ -e "$W" ] && { echo "$W exists"; exit 3; }
mkdir -p "$W/lib" "$W/abi" && cp "$B/zig/zig-out/lib/aarch64-macos/libsearch_simpli.dylib" "$B/zig/zig-out/bin/searchd" "$W/lib/"
shasum -a 256 "$W/lib/libsearch_simpli.dylib" "$W/lib/searchd" | sed "s#$W#<work>#"
L="$W/lib/libsearch_simpli.dylib"
echo "== Python"
(cd "$R" && SEARCH_SIMPLI_LIBRARY_PATH="$L" SEARCHD_BINARY="$W/lib/searchd" PYTHONPATH="$here" V4_LOADED_LOG="$W/loaded-python.txt" \
  python3 -m unittest discover -s tests > "$W/python.txt" 2>&1)
grep -E "^(Ran|OK|FAILED)|^FAIL:|^ERROR:" "$W/python.txt"
echo "Python processes and the search_simpli image each had loaded at exit (count, sha256, path):"
awk '{print $2, $3}' "$W/loaded-python.txt" | sort | uniq -c | sed "s#$W#<work>#"
echo "== Dart"
D="${DART:?set DART to the Dart SDK binary (flutter/bin/cache/dart-sdk/bin/dart)}"
(cd "$R/bindings/dart/search_simpli" && SEARCH_SIMPLI_LIBRARY_PATH="$L" "$D" test > "$W/dart.txt" 2>&1)
grep -aoE "\+[0-9]+(: All tests passed!| -[0-9]+: Some tests failed\.)" "$W/dart.txt" | tail -1
(cd "$R/bindings/dart/search_simpli" && SEARCH_SIMPLI_LIBRARY_PATH="$L" DYLD_PRINT_LIBRARIES=1 "$D" test test/search_simpli_test.dart > "$W/dart-probe.txt" 2>&1)
echo "dyld, test/search_simpli_test.dart: $(grep -a dyld "$W/dart-probe.txt" | grep search_simpli | sed -E 's/^[^/]*//' | sort -u | sed "s#$W#<work>#")"
echo "== ABI harness"
(cd "$W/abi" && ZIG_LOCAL_CACHE_DIR="$W/abi/zc" ZIG_GLOBAL_CACHE_DIR="$W/abi/zg" zig cc -std=c11 -Wall -Wextra -I "$R/zig/include" \
  "$R/zig/tests/abi_test.c" -L"$W/lib" -lsearch_simpli -Wl,-rpath,"$W/lib" -o abi_test && DYLD_PRINT_LIBRARIES=1 ./abi_test > run.txt 2>&1; echo "exit $?")
grep -E "checks passed|^FAIL" "$W/abi/run.txt"
echo "dyld: $(grep dyld "$W/abi/run.txt" | grep search_simpli | sed -E 's/^[^/]*//' | sed "s#$W#<work>#")"
