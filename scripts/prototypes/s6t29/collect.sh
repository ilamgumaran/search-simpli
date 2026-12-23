#!/bin/bash
# S6-T29 Part 1: copy text evidence from the scratch folder into docs/evidence/s6-t29/, with the scratch folder's
# path written as <scratch> and any other home path as <home> (the repository is public; check_no_home_paths.py).
# Not part of any library.
#   collect.sh SCRATCH DEST FILE...      (each FILE relative to SCRATCH; copied to DEST/<its base name>)
set -u
S="$1"; D="$2"; shift 2
mkdir -p "$D"
for f in "$@"; do
  sed -e "s#$S#<scratch>#g" -e "s#$HOME#<home>#g" "$S/$f" > "$D/$(basename "$f")"
done
