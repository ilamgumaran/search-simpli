# T-02. Whole answers of two builds, compared

- **Tool:** TB-02 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T11](../../tasks/S9-T11.md) (24 Dec 2026); built, tested, mended and merged the same day. Proposed, not approved
- **Ready:** yes
- **Depends on:** nothing
- **Waits for it:** A0, A1, A2, and every step that says "byte-equal"
- **Needs from the maintainer:** nothing
- **Size:** S: about 200 lines, most of them written (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script and its tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Almost every step promises that answers stay the same. Whoever checks that by looking at ten results misses the eleventh. `scripts/compare_answers.py` compares whole answers of two builds over all doors of `searchd` and the C library. It was written for S6-T48, stands on that branch (462 lines, with `tests/test_compare_answers.py`), and is not on `main`.

## What

1. Bring the script and its test from the branch `task/S6-T48` to `main` as they are, so that the branch and `main` hold one file. If S6-T48 merges first, this part is empty.
2. Let `--queries` take the project's question sets by name (D-J2, D-TEXT, D-LOCAL) and ask each question in `content`, `both` and `filename`, with and without a path prefix.
3. **An order report.** Where two lists differ: which places changed, both old scores as numbers and as bits, and their distance in units in the last place. Pairs of one file stand apart from pairs of two files. A2 is judged by this table.
4. A list of fields that may differ (`generation`, times), given on the command line and printed in the result. Nothing is left out without being named.

## Not in this task

Doors in parallel and Dart (T-03). Time and memory. A judgement whether a change is good.

## Acceptance

1. `main` against itself: no difference, on all three sets and three fields, exit 0, and the count of answers compared is printed.
2. The planted faults are caught: one score changed by one unit in the last place; one field left out of one door's answer; two results swapped.
3. The order report gives the right distance on made pairs: 0, 1, 4 and 5 units, across a power of two, and for the smallest numbers.
4. A run whose surfaces return nothing exits 2, as the script does now, and not 0.

## Tests to write

Its own, in `tests/test_compare_answers.py`. It is the tool behind VT-KERN-03, VT-DOOR-01, VT-PLAN-04, VT-LIST-01, VT-MEM-01 and VT-EVID-05.

**Tools needed first:** none.

## Stop and ask

- Two runs of one build differ. Then some answer is not repeatable, which is a finding about the engine.
- The branch's version has changed since: take the newer one and say so.

## For the tester

- Make the fault yourself in the engine, not in the output: change one weight in a scratch build and see that the comparer finds it.
- Answers longer than a pipe's buffer; an answer with a line break inside a path; an error answer against a result.
- A build that ends its process in the middle of the list: this must be a failure, and not a shorter list that is equal.
- Check that no question's text is written to a file outside the work folder.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** the list of allowed differences grows until it hides one that matters.
- Helps against F-13, F-32 and F-84.

## Least sure of

Whether one script should serve both the byte comparison and the order report. If it passes 800 lines, cut it.
