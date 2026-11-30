#!/usr/bin/env bash
# S6-T26 verifier: the command line's stderr without --json (ruling 3), beyond the
# parity probe: the order against `search`'s "files not searched" line, 2>&1, and
# the exit code when stderr cannot be written (closed, or a pipe with no reader).
#
#   bash probe_stderr.sh <head searchd> <main searchd> <parity work dir> <new scratch dir>
#
# <parity work dir> is probe_parity.py's (its ixF and F). Prints to stdout; the
# caller writes it to out/stderr.txt with the scratch path replaced.
set -uo pipefail
HEAD="$1"; MAIN="$2"; P="$3"; T="$4"
mkdir "$T" || exit 1
cp -R "$P/F" "$T/G"
printf '\000\001\002binary' > "$T/G/blob.bin"
head -c 2000000 /dev/zero | tr '\0' 'a' > "$T/G/big.txt"

echo "== search with two files not searched (--max-file-bytes 1000000), query 'tomato qqzzxx'"
for f in content both filename; do
  for b in main head; do
    if [ "$b" = main ]; then B="$MAIN"; else B="$HEAD"; fi
    "$B" search "$T/G" "tomato qqzzxx" --search-field "$f" --max-file-bytes 1000000 > "$T/out-$b-$f" 2> "$T/err-$b-$f"
    echo "$b $f: exit $?"
  done
  if cmp -s "$T/out-main-$f" "$T/out-head-$f"; then echo "$f: stdout identical"; else echo "$f: stdout DIFFERS"; fi
  echo "-- main stderr"; cat "$T/err-main-$f"; echo "-- head stderr"; cat "$T/err-head-$f"
done

echo
echo "== query, head, 2>&1"
"$HEAD" query "$P/ixF" "tomato beans" 2>&1

echo
echo "== stderr closed (2>&-), stdout to a file"
for q in "tomato qqzzxx" "trip dinosaur"; do
  for b in main head; do
    if [ "$b" = main ]; then B="$MAIN"; else B="$HEAD"; fi
    for cmd in query evidence; do
      "$B" "$cmd" "$P/ixF" "$q" 2>&- > "$T/c-$b-$cmd"; c1=$?
      "$B" "$cmd" "$P/ixF" "$q" --json 2>&- > /dev/null; c2=$?
      echo "$b $cmd '$q': exit $c1; with --json: exit $c2"
    done
    "$B" search "$P/F" "$q" 2>&- > "$T/c-$b-search"; echo "$b search '$q': exit $?"
  done
  for cmd in query evidence search; do
    if cmp -s "$T/c-main-$cmd" "$T/c-head-$cmd"; then echo "'$q' $cmd: stdout identical"; else echo "'$q' $cmd: stdout DIFFERS"; fi
  done
done
for b in main head; do
  if [ "$b" = main ]; then B="$MAIN"; else B="$HEAD"; fi
  "$B" search "$T/G" "trip" --max-file-bytes 1000000 2>&- > /dev/null
  echo "$b search with a files-not-searched line and no warning, stderr closed: exit $?"
done

echo
echo "== stderr a pipe whose reader has gone"
python3 -I - "$MAIN" "$HEAD" "$P/ixF" <<'PY'
import os, subprocess, sys
for name, binary in (("main", sys.argv[1]), ("head", sys.argv[2])):
    r, w = os.pipe()
    os.close(r)
    done = subprocess.run([binary, "query", sys.argv[3], "tomato qqzzxx"], stdout=subprocess.DEVNULL, stderr=w)
    os.close(w)
    print(name, "query 'tomato qqzzxx': exit", done.returncode)
PY
