# C3. Several questions in one pack, and a way to insist on completeness

- **Step:** C3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for C2
- **Depends on:** C2
- **Tools first:** T-03, T-07
- **Needs from the maintainer:** nothing beyond VD-54's yes. `require_complete` leans on [VD-04](../decisions.md), which is asked before E2: if that is refused, the option falls here too
- **Size:** M: about 300 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** fields of `evidence_pack`, one new error code `SS_ERR_INCOMPLETE` (−8) in the header and in Dart, the contracts' minor number, the package number. Each is the maintainer's
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A model often needs several things at once: when, how much, and who. Asked one by one, the packs repeat passages and each spends its own budget. Here one request holds up to eight questions, which take turns in one budget, and a passage that serves two is given once. And a caller who must not act on half the files can say so and gets an error in place of a pack that looks whole.

## What

By [the call](../design/evidence.md#the-call) and [its steps](../design/evidence.md#the-steps), 2 to 6.

1. `questions`, 1 to 8: a plan for each, all from the same counts (`planner.make`); turns: the best of the first, the best of the second, …, then the second ones; `for` names the questions a passage serves.
2. `navigation`, 0 to 20: files whose *name* fits, in a list of their own, outside the budget, through the plan for names.
3. `require_complete: true` and one state beside `searched` not 0, or unknown: the error `INCOMPLETE` with the account and without passages. The code goes into `errorCode` of `abi.zig`, the JSON-RPC numbers, the command line's exit, and Dart's error names.
4. The parity file of T-03 gets a line for every field and every error of the operation. The sentence's table is finished: each rule has a case.

## Not in this task

Vectors (C4). Sets of indexes (E2). A model's judgement of the answers.

## Acceptance

1. VT-DOOR-03: every request of the file gives equal JSON through all five doors, apart from the wrapping. Differences: **0**.
2. VT-EVID-07: turns as written, on made cases, and ties between questions as the design has them; `INCOMPLETE` for each of the five other states and for an unknown count, so also under a filter by path or time over a folder with one picture.
3. VT-QUAL-07: D-EVID's cases without an answer: by [the rule](../test-plan/data.md#a-case-without-an-answer), not one more case with passages and without the warning for the missing word than ten cut passages give. Scored from the packs of C2's counted run.
4. A request with one question gives the bytes C2 gave.
5. VT-EVID-04's checker passes over packs with 2 to 8 questions, and VT-RIGHTS-02 once more.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-DOOR-03 | differential | one request for each field and each error |
| VT-EVID-07 | unit | made cases |
| VT-QUAL-07 | quality | D-EVID, its cases without an answer |

**Tools needed first:** TB-03 ([T-03](T-03-doors-in-parallel.md)), TB-07 ([T-07](T-07-evidence-scorer.md)).

## Stop and ask

- A door cannot carry the account whole.
- "Passed off as an answer" cannot be decided by the scorer's rule for a case. Then the rule is missing, and it is C0's.
- A pack for one question is not, byte for byte, the one C2 was judged by: then VT-QUAL-07 would need the held-out half a third time, and the limit is two.

## For the tester

- **Requests of your own:** eight times the same question; seven with no match and one with thousands; a question of one letter; questions in two languages; the order of the questions turned round (what may change, and what not?).
- **Every error through every door,** and the same error twice in a row: does `ss_last_error` hold the parts?
- **`require_complete`** on a folder filled by a host, on one of the oldest form, with hidden files (the caller must not learn of them from the error).
- **Planted faults:** a door that drops `coverage`; turns that begin with the longest list; `INCOMPLETE` given for `filtered_out`.
- **Does the first question starve the last** at 2,000 bytes? Count it, and say so in the documents.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** one door is forgotten for one error.
- Helps against F-13 and F-92. Can cause F-92 anew: a question that got nothing in its turns must be seen as such.

## Least sure of

Taking turns. No case and no measurement stands behind it; it is the simplest rule that starves nobody at once.
