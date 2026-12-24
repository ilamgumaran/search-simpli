# A2. The plan, the planner and one scoring loop

- **Step:** A2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for A1, VD-03, VD-22, VD-50, VD-95, VD-96, and S6-T48 merged or refused
- **Depends on:** A1
- **Tools first:** T-01, T-02, T-05, T-06, T-08
- **Needs from the maintainer:** VD-03, VD-22, VD-50, VD-95, VD-96 (table below)
- **Size:** L: about 900 lines new, 500 gone (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** the package number and the natives. **Scores change once, by rounding, so that here and there two results that nearly tie change places; with a path prefix under `both` and `filename` they change by more.** No contract field, no format, no exported name
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| [VD-03](../decisions.md) | Yes: the asker works out the weights once, a leaf only applies them | *No:* this task falls, and with it A3, E1, E2 and all of H. A1 stays |
| [VD-22](../decisions.md) | Option A: today's title rule is a part of its own in the plan | *Option B:* about 30 lines fewer; but the title weight is chosen and judged anew, and that is a task before this one |
| [VD-50](../decisions.md) | A path prefix chooses and does not weigh, in every mode | *It weighs:* a second set of counts under a prefix stays for ever; part 5 below falls, and nothing changes for `both` with a prefix |

| [VD-95](../decisions.md#asked-after-the-outside-review) | The change of order by rounding is accepted once, however long the question, inside bounds that are proved | *No:* today's order of adding stays as a second rule, in the loop, in every plan and message, and each scoring vector is there twice. That is another design, to be written first |
| VD-96 | A phone's figure may rise by a tenth, median against median | *Another share:* one number in VT-PHONE-01. *None:* the figures are shown and stop nothing |

## Why

Today two separate loops score a question, one for `content` and one for `both` and `filename`. They add the words in different orders, so one passage can get two scores that differ in the last bit; and they count words over different sets of files as soon as a path prefix is given ([findings 1 and 2](../design/plan-and-scoring.md#what-exists-today)). Two indexes each decide by themselves how much a word weighs, so their scores cannot be compared at all. This task writes the decision down once, as a *plan*, and leaves one loop that carries it out. A user gains little on the day itself. Filters, evidence and searching several libraries all stand on it.

## What

The design is [part a](../design/plan-and-scoring.md); the rules are parts [4](../spec/04-plan.md) and [5](../spec/05-scoring.md) of the specification, above all SPEC-PLAN-01 to SPEC-PLAN-12, SPEC-PLAN-25, SPEC-SCORE-07 to SPEC-SCORE-12, SPEC-SCORE-14 and SPEC-SCORE-15.

**Part 1. The Python reference and the count of changes, then stop.** Give `src/search_platform/core.py` the planner and the one loop. Then ask every question of the four sets in `content`, `both` and `filename`, old and new, and report how many scores and how many places change, and why (VQ-201). The causes that are allowed are [the rows of the design's table](../design/plan-and-scoring.md#what-changes-once-for-one-phone), taken **one at a time**: groups in their place, title words in the question's order, the logarithm, the tie inside a file; then the prefix (part 5). For each the [allowance](../design/plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may) is worked out before the first run and not changed after it. Every pair that moves is listed with its cause, both gaps, its number of parts and its allowance. One pair that none explains stops the step before any Zig is written.

**Part 2. The parts, with nobody calling them.** *New* files in `zig/src/core/`:

| New file | Holds | Replaces, later |
| --- | --- | --- |
| `plan.zig` | `Plan`, `Group`, `Member`, the canonical form and the plan's id | |
| `plan_math.zig` | our own logarithm, by [the algorithm written down](../design/plan-and-scoring.md#making-a-plan), step for step, with its constants; `tests/test_vision_own_logarithm.py` is the same in Python and runs today | `@log` in `scoring.zig`, `kernel_bm25.zig` |
| `planner.zig` | `make(question, counts)`; `Counts` as the only sight of an index | the deciding in `Engine.queryTraced`, `Engine.computeGroups`, `filename_field.scoreQuery` |
| `leaf.zig` | `run(index, plan, scope, limits, out)` | `SparseScorer.next`, `title_field.Titled`, `filename_field.scoreQuery`, `scoreBodyGroup`, `rankChannels` |

`b` is one number for each of the three fields (0.75 in all until D1), since 110 vectors of the specification use different ones. A plan inside the library and a plan of a message have [different limits](../design/plan-and-scoring.md#making-a-plan); each limit passed is refused by its own name, before a list is opened. The runner of T-01 learns the kinds `plan`, `plan_id`, `score`, `step`, `bound`, `words` and `canonical`. Plans are read from bytes in the test build only.

**Part 3. `content` through the plan.** `Engine.queryTraced` makes a plan and runs the leaf. `scope.visibleCollection` and `scope.documentFrequency` answer `Counts`; `fold.compute`, `verb_forms.forms`, `fuzzy.compute` give the members; `fuzzy.scorerTerms` and `fold.merge` are no longer needed. The trace keeps what the query report shows today. **Stop** with the order report and the times.

**Part 4. `both` and `filename` through the same loop,** by [the rules](../design/plan-and-scoring.md#both-and-filename-as-plan-and-loop): the name channel only reports. First with the weights counted **inside** the prefix, as today, so that the loop is proven apart from the rule.

**Part 5. The weights of VD-50.** Every change of place is listed, with the judged path-prefix cases before and after (VQ-202). **Stop** for the orchestrator's reading.

**Part 6. The old loops go**: `filename_field.fuse` and what nothing calls any more. All in one release, so that scores move once. The design allows two builds inside the task (parts 1 to 3, then 4 to 6) with one release at the end.

Traps, seen in the source:

- In `content` the grouped words are added after all others; in `both` they stay in place. The one loop keeps them in place.
- Of two equal passages of one file, the title's part goes today to the one with the smaller id (`Titled.better`); the plan says the earliest (SPEC-SCORE-11).
- `score` in the answer is `1 / (60 + rank)` for `content` and the sum for `both`. Both stay as they are. The writer of the answer does it, not the loop.
- Indexes made by `import-json` do not keep a file's passages together (`Field.contiguous` is false): the loop needs its table there.
- After S6-T48 the lists are read through its cursor and lent by its cache. If that task is refused, the loop reads the decoded lists as today.

## Not in this task

Plans that come from outside as bytes, in the shipped library. Filters, orders, facets, steps (D). Vectors beyond today's behaviour (C4). Skipping by bounds. A step or cap other than one hit a file. A new field in any answer.

## Acceptance

1. VT-PLAN-01: 141 vectors, all equal; each limit and one more refused with the counter of opened lists at 0; `k` 1,000 at an engine set to 100 refused as `too_expensive`. VT-PLAN-02: the same groups and the same 32 bits in every weight as the reference's planner, all questions of D-J2, D-TEXT, D-LOCAL. VT-PLAN-03: 10,000 random pairs of index and plan, equal in full to the model and to a plain walk.
2. VT-PLAN-04: every question in three fields, and D-WANDS 480: with the causes taken one at a time, every pair that changes places is in the list with its cause and within that cause's allowance: for groups in their place, old gap and new gap together at most `2(n − 1)` units for `n` parts. Another passage of the same file only on an equal score, or where a title's part moved with it; those stand in a list of their own. The number of pairs that moved into or out of the first ten is counted for each set. **VT-PLAN-01's counter of opened lists is 0 for every refused plan.**
3. VT-PLAN-07, both halves; VT-PLAN-08 at `candidate_k` 5, 100 and 10,000; VT-PLAN-05: `content` and `both` give one passage the same bits.
4. VT-PLAN-06: ten planted leaves that leave out a group or weigh it otherwise are caught, ten of ten.
5. VT-BITS-01: one digest in Debug, `ReleaseFast`, `ReleaseSmall`, on macOS arm64 and Linux x86-64, on the iPhone and the Android phone; and a second digest over the whole answers of D-J2. VT-BITS-02: the results of our logarithm for all 276,824,065 arguments from 1 to 2^33 have the SHA-256 that the design gives, on every target.
6. VT-RIGHTS-02: 200 made folders, with hidden documents and without them: every byte equal but `generation`. VT-RIGHTS-03 is reported; it has no bar.
7. VT-QUAL-04: the gate passes; D-TEXT and D-LOCAL lose no complete answer, question by question.
8. VT-TIME-02: no cell of the baseline fails the five-run rule, at 1,000, 10,000 and 100,000 files and on D-PROSE 24,000; the highest memory of a question is not above `main`'s by more than 1 MiB.
9. VT-PHONE-01 on both phones, by the [pass mark for phones](../test-plan/README.md#phones-working-definitions): no new median above the old one by more than VD-96's share, after the old build was run against itself.
10. `docs/title-field-v1.md`, `docs/fuzzy-v1.md`, `docs/fold-groups-v3.md`, `docs/zig-engine-api.md` and the changelog say what changed once and for whom.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-PLAN-01 | vectors | D-VEC, seven kinds |
| VT-PLAN-02, VT-PLAN-05, VT-PLAN-06, VT-PLAN-08 | differential | D-J2, D-TEXT, D-LOCAL |
| VT-PLAN-03 | property | made indexes and plans |
| VT-PLAN-04, VT-PLAN-07 | differential | the three sets; D-WANDS 480 |
| VT-BITS-01, VT-BITS-02 | equal bits | made ranges; scores of D-J2 |
| VT-RIGHTS-02, VT-RIGHTS-03 | rights, time | made folders |
| VT-QUAL-04 | quality | D-J2, D-TEXT, D-LOCAL |
| VT-TIME-02 | time | D-TIMING, D-PROSE |
| VT-PHONE-01 | device | D-PHONE |

**Tools needed first:** TB-01 grown to plans ([T-01](T-01-vector-runner.md)); TB-02 ([T-02](T-02-answer-comparer.md)); TB-05 ([T-05](T-05-digest-of-bits.md)); TB-06 ([T-06](T-06-phone-measures.md)); D-PHONE from TB-08 ([T-08](T-08-phone-shaped-index.md)). **D-WANDS** is fetched by the person who runs it.

## Stop and ask

- A pair changes places and none of the causes explains it, or it lies outside its allowance. **The allowance is not widened to fit it.**
- A digest differs between two targets and the written order of operations does not say why.
- One class of question is slower by the rule. Do not trade it against another.
- The title rule cannot be carried by the plan without a loss on a judged set: VD-22 goes back to the maintainer.
- Any field of an answer, warning or report would have to change its name or meaning.
- More than two attempts at the same red test.

## For the tester

- **Judge the order report pair by pair.** Work the allowances out yourself from the proof before you see the builder's list. Recompute both scores of each pair with exact fractions, and see whether the cause named is the cause. The builder's script and his loop may share one mistake.
- **Random plans of your own maker**, with weights that are equal, huge, tiny, negative zero; a group of one member and of 32; forty groups; a question that is one word four times.
- **Planted faults:** a grouped word added last; the title given to the smaller id; the average taken inside the prefix; the plan's `asked` counting repeated words; a member weighted twice; the logarithm of the platform instead of ours; one part added twice; a weight one step too high. Say for each which test caught it. One that none catches is a finding.
- **Corpora:** empty; one file; one file with 5,000 passages; 48,000 files; Tamil; accents in both spellings; words of 60 to 400 letters; an index from `import-json` with its passages out of order; an index without name sections; one with more than 64 label sets in a root.
- **The first question on a new handle**, by itself, with its time and memory. S6-T48's builder had not named that cost, and its tester found it.
- **Eight threads** on one handle, each with another question and other labels.
- **Older folders:** all kept formats, answers compared through the plan.
- **Damaged input that passes the checksums** (the checksum made right again): a list whose passage number is past the end, a title table with a wrong length. An error by name, never the end of the process.
- **What will be claimed:** "order changes only between almost equal scores, inside a proved bound". Search for one counterexample for an hour: long questions, many title words, two passages of one file. The proof is on paper; the searches behind it were run on formulas and not on the engine.

## On a phone

The four figures (VT-PHONE-01), the old build and the new in turns on one day, on D-PHONE; and the digest of VT-BITS-01. The orchestrator takes them.

## Risks

- **Most likely to go wrong:** the special cases of `both` (ranks that are reported, passages cited, ties inside a file). They are many, and each is visible in an answer.
- The largest single risk to today's behaviour in the whole order of work.
- Can cause F-02, F-84 (two loops drift), F-85 (a digest that proves too little), F-66 (a phone made worse), F-32 (hidden documents show in a score). Closes F-02, F-07, F-08, F-80 and F-84 for one engine.

## Least sure of

Whether 900 lines is right, and whether the step should be two tasks. If part 3 ends with a clean order report, the second half is safer as a task of its own, unreleased between them.
