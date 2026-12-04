#!/bin/bash
# S6-T29 rework 1, Part B: the summaries of sets R (runs 71-75) and WR (81-85) from the committed rows, as
# orders-rework1.txt says they are read. Not part of any library.
#   summarize_rework1.sh REPO
set -u
R="$1"; D="$R/docs/evidence/s6-t29/timing-rework1"; P="$R/scripts/prototypes/s6t29"
q=("$D"/query-run7[1-5].jsonl); w=("$D"/writer-run8[1-5].jsonl)
python3 -I "$P/speed.py" S S2,Sr,O "${q[@]}" > "$D/speed-against-S.txt"
python3 -I "$P/speed.py" Sr O "${q[@]}" > "$D/speed-O-against-Sr.txt"
python3 -I "$P/speed.py" S2 S,Sr,O "${q[@]}" > "$D/speed-against-S2.txt"
python3 -I "$P/writer_summary.py" wS "${w[@]}" > "$D/writer-against-wS.txt"
python3 -I "$P/writer_summary.py" wSr "${w[@]}" > "$D/writer-against-wSr.txt"
