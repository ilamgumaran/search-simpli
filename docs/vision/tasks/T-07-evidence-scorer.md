# T-07. The scorer of evidence packs

- **Tool:** TB-07 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** waits for VD-54 (the form of the pack's answer); its bootstrap and its counting can be written before
- **Depends on:** nothing
- **Tools first:** T-04
- **Waits for it:** C2, then C3, C4, and D1 for the bootstrap
- **Needs from the maintainer:** VD-54, with the approval of S7-T5. Written on the recommendation, a new operation whose answer has the form drawn in [the evidence part](../design/evidence.md#the-call). If it is refused, the scorer reads ordinary results, as `evidence_pack_replay.py` does
- **Size:** S: about 250 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script and its tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

C2 is judged by one figure: in how many cases are all needed facts inside the first 6,000 bytes. If the scorer believes the pack about its own size or its own lines, a wrong pack scores well. So the scorer takes the pack apart and looks into the files itself.

## What

1. Take a pack apart: bytes counted anew, each piece compared with the lines of the file, no line twice, any beginning of the list a valid smaller pack, order as promised, no two pieces that touch. **Every piece, every `also_in` and every file name against a list of the files the asker may see,** which the maker of the folder writes; the scorer never asks the engine for it.
2. Count complete cases inside 2,000, 6,000 and 20,000 bytes, and the same for *today's way*: ten passages, cut to the same bytes. And for a second opponent: ten passages, each joined with the one before and the one after it in its file, cut to the same bytes. By kind of case and for Tamil as well. The rule for a fact is that of the 58-case scorer.
3. The paired bootstrap over questions: 10,000 draws, 95 %, seed given. Won, lost and equal counts beside it.
4. The cases without an answer by [their rule](../test-plan/data.md#a-case-without-an-answer).
5. It reads cases through T-04, and prints for held-out ones only what T-04 allows.

Ground: `measure`, `summarize` and `paired_prefix` in `scripts/evidence_pack_replay.py`; `within_budget` and `part_held` in `scripts/local_context_score.py`.

## Not in this task

The pack. A judgement by a model.

## Acceptance

1. On D-LOCAL's tuning half, today's way scored by this tool and by `local_context_score.py` gives the same count at 6,000 bytes.
2. Planted faults are caught: a line twice; a piece whose text is not in the file; `bytes` one too small; a hidden file's line; a hidden copy named in `also_in`.
3. The interval equals one from a second implementation on made data, to the third decimal.

## Tests to write

Its own. It is the tool behind VT-EVID-04, VT-QUAL-06 and VT-QUAL-07.

**Tools needed first:** TB-04 ([T-04](T-04-held-out-keeper.md)).

## Stop and ask

- **Before this task is cut:** T-04 is built ([S9-T1](../../tasks/S9-T1.md)). It takes the scorer as a program on its command line, gives it the commit, the budgets and the cases, and takes back one pair of true or false for each budget of each case; it counts the interval itself, exactly. So one attempt gives one comparison, and the second opponent of point 2 and what VT-QUAL-07 counts have no place in that answer ([VQ-322](../open-questions.md)). Point 3 of "What" then holds for tuning cases only.
- The two scorers disagree on one case of the tuning half: find out which is right before anything else.

## For the tester

- Files that end without a line break; `\r\n`; a line of 100,000 characters; two files with the same text.
- A fact whose lines are split over two pieces that touch: complete or not? The rule must say.
- Draw the bootstrap by hand for four cases.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** both ways are cut to the budget by different rules, and the gain is the rule's.
- Helps against F-69, F-91 and F-92.

## Least sure of

Whether ten cut passages are a fair opponent. The second one, with neighbours, is stronger and is no bar; S6-T27's options, if merged, would be a third.
