#!/bin/zsh
# S6-T25 verifier: the smaller checks, as real processes.
# usage: zsh probe_misc.sh <fresh scratch dir> <main searchd> <head searchd> <repo>
# Writes nothing outside <scratch dir>; removes nothing.
set -u
W=$1; MAIN=$2; HEAD=$3; REPO=$4
[ -e "$W" ] && { echo "$W exists: give a fresh folder"; exit 2; }
mkdir -p "$W" && cd "$W"

echo "== S2: what query prints, in each mode (head)"
mkdir d && printf '# Alpha\nalpha beta gamma\n\n## Two\nbeta delta\n' > d/a.md && printf 'beta in text\n' > d/b.txt
$HEAD index d --out idx >/dev/null && $HEAD index d --out idxf --filename-index >/dev/null
for args in "query idx beta" "query idx beta --top-k 1" "query idx beta --json --top-k 1" \
            "query idxf beta --search-field both --top-k 1" "query idxf a --search-field filename --top-k 1" \
            "search d beta --top-k 1" "evidence idx beta --top-k 1"; do
  echo "\$ searchd $args"; $HEAD ${=args}; echo "[exit $?]"
done

echo "\n== S4: JSON-RPC apply_changes with float tokens for expect_generation (index at generation 1)"
for b in $MAIN $HEAD; do
  for t in 5.0 1e5 1e19 9.3e18 1.5; do
    printf '%s %s: ' ${b:h:h:t} $t
    printf '{"jsonrpc":"2.0","id":1,"method":"apply_changes","params":{"expect_generation":%s,"changes":[]}}\n' $t \
      | $b serve idx --allow-write
  done
done

echo "\n== Fixture: main's searchd writes tests/fixtures/index-u64-max-537db1c/ byte for byte"
mkdir fx && mkdir fx/docs && printf 'alpha beta\n' > fx/docs/a.md
(cd fx && $MAIN index docs --out out --analyzer v2 --generation 18446744073709551615)
(cd fx && $MAIN index "$W/fx/docs" --out out-abs --analyzer v2 --generation 18446744073709551615 >/dev/null)
for f in $REPO/tests/fixtures/index-u64-max-537db1c/*; do
  n=${f:t}
  cmp -s $f fx/out/$n && a=same || a=DIFF
  cmp -s $f fx/out-abs/$n && b=same || b=DIFF
  echo "$n: relative folder $a, absolute folder $b"
done
echo "written besides the fixture: $(cd fx/out && ls | grep -v -x -F -f <(ls $REPO/tests/fixtures/index-u64-max-537db1c) | tr '\n' ' ')"

echo "\n== A FIFO inside a walked folder, and as the --changes / import file (5 s limit)"
mkdir ff && echo alpha > ff/a.md && mkfifo ff/pipe.txt && mkfifo changes.fifo
for b in $MAIN $HEAD; do
  for args in "index ff --out o-${b:h:h:t}" "search ff alpha" "apply x-${b:h:h:t} --changes changes.fifo" "import-json y-${b:h:h:t} changes.fifo"; do
    printf '%s %s: ' ${b:h:h:t} "$args"
    python3 -I -c '
import subprocess, sys
try:
    p = subprocess.run(sys.argv[1:], capture_output=True, timeout=5)
    print("exit", p.returncode, len(p.stdout), "B stdout", p.stderr[:120])
except subprocess.TimeoutExpired:
    print("still waiting after 5 s (a FIFO open blocks until a writer comes)")
' $b ${=args}
  done
done
