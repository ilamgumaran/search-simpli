#!/bin/bash
# S6-T28 verifier, fourth pass (V2): 138e57d against 4bf9cb6 (rework 4), every record and every index file.
#   bash v2_compare.sh SCRATCH REPO
# (r2 below is 138e57d's ReleaseSmall searchd, r3 is 4bf9cb6's; the names are kept from verify3/v5_compare.sh.)
set -u
S=$1
REPO=$2
V2=$REPO/docs/evidence/s6-t28/verify2
O=$S/v4/v2
mkdir -p "$O"
R2=$S/bin/r3-rs/bin/searchd
R3=$S/bin/r4-rs/bin/searchd
cd "$S" || exit 1
python3 -I "$V2/records_compare.py" "$R2" "$R3" "$O/rc" vf="$S/vf/root" judged="$S/corp/judged" fixtures="$S/r3-src/fixtures" \
  p10="$S/v2/p10" adv="$S/v2/adv" docs="$S/r3-src/docs" tamil="$S/corp/tamil-10k" prose="$S/corp/prose-10k" timing="$S/corp/timing-10k" vfapply="apply:$S/v2/rerun/vf-idx.changes.json"
echo "rc exit $?"
# Incremental: the judged folder and my 44 files, walk-built, one file changed, one added, one removed, --update;
# then the apply-built vf index with one change, one move and one remove; every file compared with cmp.
for name in judged vf; do
  src=$S/corp/judged
  [ "$name" = vf ] && src=$S/vf/root
  mkdir -p "$O/incr-$name"
  cp -R "$src" "$O/incr-$name/folder"
  for b in r2 r3; do
    bin=$R2
    [ "$b" = r3 ] && bin=$R3
    "$bin" index "$O/incr-$name/folder" --out "$O/incr-$name/$b" --filename-index > /dev/null
  done
  f=$(cd "$O/incr-$name/folder" && find . -type f -name '*.md' | sort | head -1)
  g=$(cd "$O/incr-$name/folder" && find . -type f -name '*.txt' | sort | tail -1)
  printf '\nan added line on 2026-12-01 for 12.50\n' >> "$O/incr-$name/folder/$f"
  printf 'a new file\n' > "$O/incr-$name/folder/new-file.txt"
  rm "$O/incr-$name/folder/$g"
  for b in r2 r3; do
    bin=$R2
    [ "$b" = r3 ] && bin=$R3
    "$bin" index "$O/incr-$name/folder" --out "$O/incr-$name/$b" --update > "$O/incr-$name/$b.report"
  done
  n=0; d=0
  for x in "$O/incr-$name/r2"/*; do
    n=$((n + 1))
    cmp -s "$x" "$O/incr-$name/r3/$(basename "$x")" || { d=$((d + 1)); echo "  differs: $(basename "$x")"; }
  done
  echo "incremental $name (changed $f, added new-file.txt, removed $g): $n files, $d differ; reports equal $(cmp -s "$O/incr-$name/r2.report" "$O/incr-$name/r3.report" && echo yes || echo no); only in r3: $(ls "$O/incr-$name/r3" | grep -vxF -f <(ls "$O/incr-$name/r2") | tr '\n' ' ')"
done
printf '{"changes":[{"op":"change","root_id":"v","path":"%s","content_base64":"%s","mtime_ms":1764500000000},{"op":"remove","root_id":"v","path":"%s"}]}' \
  "$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["changes"][0]["path"])' "$S/v2/rerun/vf-idx.changes.json")" \
  "$(printf 'changed by an update\n' | base64)" \
  "$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["changes"][-1]["path"])' "$S/v2/rerun/vf-idx.changes.json")" > "$O/upd.json"
for b in r2 r3; do
  bin=$R2
  [ "$b" = r3 ] && bin=$R3
  "$bin" apply "$O/apply-$b" --changes "$S/v2/rerun/vf-idx.changes.json" > /dev/null
  "$bin" apply "$O/apply-$b" --changes "$O/upd.json" > "$O/apply-$b.report"
done
n=0; d=0
for x in "$O/apply-r2"/*; do
  n=$((n + 1)); cmp -s "$x" "$O/apply-r3/$(basename "$x")" || { d=$((d + 1)); echo "  differs: $(basename "$x")"; }
done
echo "apply update (one change, one remove): $n files, $d differ; reports equal $(cmp -s "$O/apply-r2.report" "$O/apply-r3.report" && echo yes || echo no)"
