#!/bin/sh
# S6-T25: regenerate tests/fixtures/index-u64-max-537db1c/, an index published
# at generation 18446744073709551615 (u64's maximum) by the engine at commit
# 537db1c, the last `main` whose `searchd index --generation` took a number
# above int64's maximum. S6-T25 refuses a caller's number above int64's maximum
# everywhere, so a caller of this checkout can no longer publish it; the
# engine's own numbering (highest trace plus one) still can, from a directory
# at u64's maximum minus one (docs/journey/03-next.md, a row waiting on the
# maintainer), but this fixture records the caller's publish. The input is one file, `a.md` holding "alpha beta", indexed with
# `searchd index --analyzer v2 --generation 18446744073709551615`.
# tests/test_cli_process.py copies it to show NoFreeGeneration naming all four
# canonical traces at the maximum.
#
# Usage, from anywhere inside the repository, with zig 0.16.0 on PATH:
#   sh tests/fixtures/gen_index_u64_max_537db1c.sh
# The output is deterministic: a second run leaves `git status` clean. The
# build's scratch directory is left in place and printed (delete it by hand).
set -eu
pin=537db1c
max=18446744073709551615
repo=$(git rev-parse --show-toplevel)
work=$(mktemp -d)
git -C "$repo" archive "$pin" zig contracts | tar -x -C "$work"
(cd "$work/zig" && zig build -Doptimize=ReleaseSmall --cache-dir "$work/.zig-cache" >/dev/null)
out="$repo/tests/fixtures/index-u64-max-537db1c"
mkdir -p "$out"
for name in MANIFEST INDEX-STATE.json documents-$max.hybseg lexical-$max.hyblex source-$max.hybsrc \
    state-$max.hybstate WRITER.LOCK; do
    rm -f "$out/$name"
done
mkdir "$work/docs"
printf 'alpha beta\n' > "$work/docs/a.md"
# A relative folder, so nothing of this machine's paths lands in the index.
(cd "$work" && ./zig/zig-out/bin/searchd index docs --out "$out" --analyzer v2 --generation $max >/dev/null)
rm -f "$out/WRITER.LOCK"
ls -l "$out"
echo "build scratch left at $work"
