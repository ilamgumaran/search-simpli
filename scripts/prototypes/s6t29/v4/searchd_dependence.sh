#!/bin/bash
# S6-T29 rework 2 (V7): which Python tests depend on SEARCHD_BINARY. The test modules that read it are run twice:
# with SEARCHD_BINARY naming the given searchd, and with it naming a path that does not exist, Zig off PATH and
# SEARCH_SIMPLI_NO_ZIG=1 (so no module can build a searchd of its own). The tests that run only in the first are the
# ones that used the given binary. Not part of any library.
#   searchd_dependence.sh REPO SEARCHD
set -u
R="$1"; B="$2"
cd "$R" || exit 3
mods=()
for f in tests/*.py; do grep -q SEARCHD_BINARY "$f" && mods+=("tests.$(basename "$f" .py)"); done
echo "${#mods[@]} test modules read SEARCHD_BINARY"
echo "searchd: sha256 $(shasum -a 256 "$B" | cut -c1-16)"
unset SEARCH_SIMPLI_LIBRARY_PATH
a=$(SEARCHD_BINARY="$B" python3 -m unittest "${mods[@]}" 2>&1 | grep -E "^Ran |^OK|^FAILED" | tr '\n' ' ')
echo "SEARCHD_BINARY = that searchd: $a"
b=$(PATH=/usr/bin:/bin SEARCH_SIMPLI_NO_ZIG=1 SEARCHD_BINARY=/nonexistent/searchd python3 -m unittest "${mods[@]}" 2>&1 | grep -E "^Ran |^OK|^FAILED" | tr '\n' ' ')
echo "SEARCHD_BINARY = a path that does not exist, Zig off PATH, SEARCH_SIMPLI_NO_ZIG=1: $b"
