#!/bin/bash
# S6-T29 Part 1, ruling 6: rule6.py over every set of timed rows in the repository from S6-T20 on (head against
# main with main2, cl, ci as controls; and main2 judged as the head against main with cl, ci: an A/A inside each set)
# and over S6-T29's own sets (pairs and A/A arrangements). Not part of any library.
#   rule6_all.sh REPO ROWS29       (ROWS29: the folder holding S6-T29's query-run<N>.jsonl)
set -u
R="$1"; O="$2"
P="python3 -I $R/scripts/prototypes/s6t29/rule6.py"
D="$R/docs/evidence"
echo "S6-T29 Part 1, ruling 6: the rule of 2026-11-17 and four variants of its threshold (scripts/prototypes/s6t29/rule6.py)."
echo "Rows: docs/evidence/<task>/.../query-run*.jsonl (S6-T20 to S6-T28) and docs/evidence/s6-t29/timing/ (S6-T29)."
for d in s6-t20/timing s6-t21/timing s6-t21/timing/retake s6-t23/timing s6-t24/timing s6-t25/timing \
         s6-t25/timing/retake s6-t28/timing s6-t28/rework4-timing; do
  echo
  $P "$d head" main head main2,cl,ci "$D/$d"/query-run*.jsonl
  $P "$d A/A (main2 as head)" main main2 cl,ci "$D/$d"/query-run*.jsonl
done
echo
$P "S6-T29 pair O-B" Omain OB Omain2,OclB,OciB "$O"/query-run1[1-5].jsonl
$P "S6-T29 pair O-C" Omain OC Omain2,OclC,OciC "$O"/query-run1[1-5].jsonl
$P "S6-T29 pair F-B" Fmain FB Fmain2,Fcl,Fci "$O"/query-run5[1-5].jsonl
$P "S6-T29 pair F-C" Fmain FC Fmain2,Fcl,Fci "$O"/query-run5[1-5].jsonl
$P "S6-T29 pair M-B" Mmain MB Mmain2,MclB,MciB "$O"/query-run6[1-5].jsonl
$P "S6-T29 pair M-C" Mmain MC Mmain2,MclC,MciC "$O"/query-run6[1-5].jsonl
echo
$P "S6-T29 A/A in S, head Saa1" Saa2 Saa1 Saa3,Scl,Sci "$O"/query-run2[1-5].jsonl
$P "S6-T29 A/A in S, head Saa2" Saa3 Saa2 Saa1,Scl,Sci "$O"/query-run2[1-5].jsonl
$P "S6-T29 A/A in S, head Saa3" Saa1 Saa3 Saa2,Scl,Sci "$O"/query-run2[1-5].jsonl
$P "S6-T29 A/A in O, head Oaa1" Oaa2 Oaa1 Oaa3,Ocl,Oci "$O"/query-run3[1-5].jsonl
$P "S6-T29 A/A in O, head Oaa2" Oaa3 Oaa2 Oaa1,Ocl,Oci "$O"/query-run3[1-5].jsonl
$P "S6-T29 A/A in O, head Oaa3" Oaa1 Oaa3 Oaa2,Ocl,Oci "$O"/query-run3[1-5].jsonl
