# T-14. One collection, cut into many indexes

- **Tool:** TB-14 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T14](../../tasks/S9-T14.md) (24 Dec 2026); built, tested, mended and merged the same day. Proposed, not approved
- **Ready:** yes, though nothing uses it before E1
- **Depends on:** nothing
- **Tools first:** T-02
- **Waits for it:** E1, then E2, F3, G1
- **Needs from the maintainer:** nothing
- **Size:** S: about 200 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script and its tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

E1 promises that seven indexes answer exactly as one. To try it, one collection must be cut into 2, 7 and 50 indexes in many ways, and whole answers must be compared. The cut itself must be above suspicion: a file never split, none lost, none twice unless on purpose.

## What

1. Cut a folder by file into *n* parts, by three rules: at random from a seed, by the first folder of the path, and unevenly (one part with nine tenths). Build each with `searchd index`, and the whole with the same options.
2. On request: doubles (one file in two parts), one part made with another analyser, one damaged, one empty.
3. Compare whole answers with T-02's comparer, generation and part names set aside by name.
4. Until E1's join exists, a plain sort in Python stands in its place, over the lists of today: it must show that today's lists do **not** join, which is E1's reason.

## Not in this task

The join, the summed counts (E1).

## Acceptance

1. For every cut: the files of the parts, counted, are the files of the whole.
2. The planted fault is caught: a list one shorter than *k*.
3. The number of D-J2's questions whose joined answer differs today, from one index's, stands in the Report for 2, 7 and 50 parts.

## Tests to write

Its own. It is the tool behind VT-SET-01, VT-SET-05, VT-SET-12, VT-TIME-05, VT-MACH-06 and VT-SEG-01.

**Tools needed first:** TB-02 ([T-02](T-02-answer-comparer.md)).

## Stop and ask

- One index of the whole and one part that holds everything do not give equal answers.

## For the tester

- Paths that differ in the two orders one could sort by; files with equal text in different parts.
- More parts than files.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** all cuts are even, and the hard case (a word that only a small part holds) is never made.
- Helps against F-01, F-03 and F-95.

## Least sure of

Nothing large. It is the smallest risk in this folder.
