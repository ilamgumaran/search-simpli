# The order of work

**Status: Proposed.** Part of the [design](README.md). Written for S8-T5, which cuts the tasks; what each step is tested by stands in the [test plan](../test-plan/by-step.md). Each step leaves a working engine, has one measure, and can be the last. "Size" is a guess in product lines, tests not counted.

**Rules for every step:** the present answers do not change unless the step says so; the timing rule of the project's machines holds; `scripts/j2_gate.py` passes; the library's size is reported, from the build; open, memory and first question are read on real phones **at the steps [the table of phones](../test-plan/README.md#phones-working-definitions) names**, and at no other; the Python reference and the specification's vectors move with the engine.

```mermaid
flowchart LR
  A1 --> A2 --> A3 --> E1 --> E2
  A0 --> C2
  A0 --> E2
  B1 --> B2
  B2 --> D4
  B2 --> C4
  A2 --> C2
  C1 --> C2 --> C3
  A3 --> D2
  B1 --> D1 --> D2 --> D3 --> D5
  D3 --> D6
  A2 --> D7
  E2 --> H1
  F1 --> F2
  F1 --> F3
  B3 --> F3
  E2 --> F3
```

## A. The ruler (phase 0, and the ground of phases 1 to 3)

| Step | Builds | Needs | Measure, and reason to stop | Size | Opens |
| --- | --- | --- | --- | --- | --- |
| **A0** | Interface debts paid: four small files in `ops/` ([which](interfaces.md#one-operation-one-place)) | nothing | All answers byte-equal; the checker's `ALLOWED` holds no pair of kind `debt` and no new pair | 500 moved | C2, E2 |
| **A1** | Prepared kernel, logarithm once a word, in today's loops | nothing | **All bytes equal.** Words in over 10 % of files at least 5 % faster. *Stop:* one byte of an answer differs, or the median gain on words in over 10 % of files is under 5 %, or another class of question is slower by the five-run rule. Then A1 ends without a merge and the kernel comes with A2. **That counts as A1 done** for every step that waits for A1 | 150 | A2 |
| **A2** | Plan, planner, one loop, own logarithm; `content`, `both` and `filename` through it ([the rules](plan-and-scoring.md#both-and-filename-as-plan-and-loop)) | A1; VD-03, VD-22, VD-50, VD-95, VD-96; S6-T48 merged or refused | Causes taken one at a time; every pair that changes places is listed with its cause, its two gaps and its parts, and lies within the [allowance worked out for that cause](plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may) (order of adding: `2(n − 1)` units, proved); `both` and `filename` with a prefix apart; bits equal on arm64 and x86-64. *Stop:* a pair no cause explains, a judged question worse, or a class slower | 900 new, 500 gone | C2, A3, D7 |
| **A3** | `ranked` and `merge.join` with one list | A2 | Byte-equal; not slower | 300 | D2, E1 |

A2 is the largest single risk to today's behaviour. It can be cut in two: first `content`, then `both` and `filename`, with one release at the end.

## B. The store and the handle (phase 4 step 1; any time)

| Step | Builds | Needs | Measure, and reason to stop | Size | Opens |
| --- | --- | --- | --- | --- | --- |
| **B1** | Section table with a class and a form for each entry; waiting list in one place; counts; readers for all of it, kept files and d3 included; **a saved table for each older generation, written by every writer, the import too, and prune and cleanup by the nine rules from the start** ([new behaviour](store.md#2a-which-generations-stay-once-files-are-shared)), since this library may one day update a folder that B2 has written. The short record for waiting files. The warning about a synced folder in a write's report (VD-97). The two refusals of VD-81 and VD-82, if they are taken. **In two releases** ([VD-98](../decisions.md#asked-after-the-outside-review), a working assumption): first the library that only reads the new form, one release later the one that writes it. **The second is one-way** | VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86, VD-97, VD-98, S6-T68's choice; S6-T48 settled | Phone base: one change under 15 MB (about 11.9 expected; plain ds would give 15.1), open and highest memory not worse, answers equal, older library refuses by name. *Stop:* memory or open worse | 1,000 to 1,400 (with d3's reader) | B2, C4, D1 |
| **B2** | Writer keeps unchanged files; status by counts (VD-53) | B1 | Waiting entries only: about 6.7 MB (ds). Crash and prune tests through thirty generations, with `keep_generations` 1, 2, 20 and none | 400 | D4 |
| **B3** | `ss_open_with`, budgets, tables that are lent and given back, `ss_trim`, `ss_prepare` | S6-T48; VD-61, VD-85 | Default path byte-equal and not slower; trimmed to within 1 MiB of the base | 400 | phones |

B1's reader must be complete at its first release: what it cannot read then is a second step later. **Why the reader goes out first** (VD-98): then the release before the switch can open what the switch writes, and an app that has to go back *one* version keeps its index. Going back two versions still means building anew.

## C. Evidence (phase 1)

| Step | Builds | Needs | Measure, and reason to stop | Size | Opens |
| --- | --- | --- | --- | --- | --- |
| **C0** | **The held-out set, at least 160 cases**, by [the method](../test-plan/data.md#d-evid-in-detail), and the plan of measuring | VD-84 ([answered](../decisions.md#taken): in the repository) | Frozen before C2 is run on it | no code | C2 |
| **C1** | Coverage words and account, with the walk's counts of files not read put into `meta` ([what is stored](evidence.md#what-the-index-stores-of-files-it-did-not-search)); filter by exact paths, whole-folder prefix, kind, time | S7-T5 approved | Sum of states right on made folders; hidden files change no byte | 400 | C2 |
| **C2** | `evidence_pack` for one question; pieces joined, copies joined | A0, A2, C1, C0, VD-54, VD-83 | More facts within 6,000 bytes, beyond the 95 % interval; at 2,000 and 20,000 not worse by more than the margin the set can show, 10 points (VD-83); `search_knowledge` byte-equal and not slower. *Stop:* two honest attempts without gain | 700 | C3 |
| **C3** | Several questions; navigation; `require_complete`; all front doors | C2 | Parity of all doors; right silence not worse | 300 | |
| **C4** | Host vectors in the form VD-58 chooses: section, two calls, fusion at the end | A2, B2 (its writer is what leaves the text alone when only vectors are added), VD-58, VD-60, CAP-21's questions | A judged set of paraphrases better; names and numbers not worse; an index without vectors byte-equal | 1,200 | |

## D. Commerce (phase 2)

| Step | Builds | Needs | Measure, and reason to stop | Size | Opens |
| --- | --- | --- | --- | --- | --- |
| **D0** | Phase 0's WANDS run on all 480 questions; a generated catalogue of 100,000 and a million | nothing | Baseline written down | scripts | all D |
| **D1** | Records, declaration, `HYBVAL01`, title of a record | B1, VD-57 | nDCG@10 on 480 above D0's beyond noise; update = fresh build | 1,200 | D2 |
| **D2** | Filters and order keys in plan and walk | A3, D1 | Equal to a plain walk, 10,000 random catalogues; file index not slower | 600 | D3 |
| **D3** | Facets | D2 | p95 under 50 ms: 100,000 items, 3 filters, 5 facets. *Stop:* library a third larger, or a phone slower: make it a build option | 500 | D5, D6 |
| **D4** | Side values | B2, D1, VD-56 | 100,000 prices: under 2 MB written, not counting the state; readers see all old or all new | 250 | |
| **D5** | Groups with one cap, group counts; nested caps **if VD-55 is yes** | D3; VD-55 for the nested ones only | Equal to sorting everything; if VD-55 is yes, with nested caps in random trees | 400 | |
| **D6** | Steps, synonyms, placed results | D3 | Shop's order as asked; reasons shown | 500 | |
| **D7** | `fuzzy-v2` | A2; a set of 200 words | No true rare word lost. *Stop:* one class lost | 200 | |

D4 writes the state section too (at least 36 bytes a record: 3 to 10 MB at 80,000). If a shop's prices change every minute, that is the cost to look at first: a record index needs no waiting list and a leaner state, to be settled in D1.

## E. Several indexes (phase 3)

| Step | Builds | Needs | Measure, and reason to stop | Size | Opens |
| --- | --- | --- | --- | --- | --- |
| **E1** | `Counts` summed; join of many lists; doubles; in the reference too | A3 | 1, 2, 7, 50 parts equal byte for byte on both processors. *Stop:* not to be had | 500 | E2 |
| **E2** | `ss_set_*`, reports, pages, all doors | E1, A0, VD-04 | 7 parts under +30 % | 500 | H1 |

## Is each step deep enough to build?

Asked after the [second reading](../reviews/2026-12-23-second-reading-spec-and-design.md), and again after the outside review of 23 December, which called every step of this table but A0 and A1 not ready. Its findings were checked one by one; most held. What stands here is after their mending ([S8-T9](../../tasks/S8-T9.md), [S8-T8](../../tasks/S8-T8.md)), **by the hand that mended them. Nobody else has read it since.** "Yes" means: a builder who has read the part need not invent a rule that another step or a user would meet. It does not mean that the step is approved, or that its sizes are right. Every step also waits for what its row above names.

| Step | Deep enough? | Still missing |
| --- | --- | --- |
| **A0** | Yes | Nothing |
| **A1** | Yes | Nothing |
| **A2** | Yes, for all three fields, roots and prefix, since the outside review: its first bar ("4 units") was false, and its logarithm had no algorithm. Now the bound is proved and the logarithm was run on every argument | VD-95 (is rounding's change of order accepted) and VD-96 (the phone's share), before the first run. The count behind VQ-201: how many orders really move. It is the step's own first result, and the step may stop on it |
| **A3** | Yes, for one list | Nothing |
| **B1** | Yes on paper, since the third reading: before it the rules of retention lost files in four ways. They now run as [a model](../../../tests/test_vision_retention_model.py) in the repository's checks; **the engine has none of them**. It is the step with the most new behaviour where a fault loses data | VD-81 for both modes with vectors, VD-97 and VD-98, new since the outside review. A ruling on rules 6 to 9 of [2a](store.md#2a-which-generations-stay-once-files-are-shared). The true size of `meta` on a phone (VQ-211); the space for the first update (VT-STORE-22). Its task is cut in three ([B1a](../tasks/B1a-section-table-and-readers.md), [B1b](../tasks/B1b-one-waiting-list-and-prune.md), [B1c](../tasks/B1c-the-switch-one-way.md)) |
| **B2** | Yes | Nothing |
| **B3** | Yes, since the outside review: the lease rules as first written freed a table under its reader. They now have one reading and were run as a model, outside the repository | The default of `question_bytes`: measured in the step (VD-85) |
| **C0** | Method and tool, yes; the marks between 85 and 95 %, the persons and the cases without an answer have rules since the outside review | The persons; the place is answered since 27 Dec 2026 (VD-84: in the repository, so held out but not blind). The 40 to 80 hours of reading that [data](../test-plan/data.md) guesses, which nobody has promised |
| **C1** | Yes, since the outside review: under a filter by path or time the files that are not text are *unknown*, and the answer is then not complete | S7-T5's approval of the words. The size of `not_read` counts is trivial; a host's own list of kinds is not used. Whether each such file gets an entry of its own (VQ-321) |
| **C2** | Yes, since the outside review: the packing is five rules with worked cases, tried on 200,000 made rows by a model outside the repository | The half-score rule and turns among questions are first values (VQ-204), to be set on the tuning half |
| **C3** | Yes | Nothing of its own. The sentence's table of rules is written in the step, with a case for each |
| **C4** | The store, the calls and the arithmetic, yes | CAP-21's six open questions; the judged paraphrases (D-PARA); the form (VD-58) |
| **D0** | Yes | D-CAT's spread is a guess until a shop shows one |
| **D1** | **Not quite** | How a long record is cut (`record-v1`, VQ-119) and whether a field may have several values (VQ-113). Both change what is written to disk, so they come before the task is cut. That a file is cut by its *name* and not by its key is settled (SPEC-PASS-02, VD-93) |
| **D2, D3** | Yes, once D1 is | Several values again, for counts and order |
| **D4** | Yes | Nothing |
| **D5** | Yes with one cap | Nested caps wait for VD-55 and VQ-102 |
| **D6** | **Not quite** | The share that makes a coarse step (VQ-206), and what a place is worth to a shop |
| **D7** | Yes | D-MISS, the set of misspellings: 100 and 100 in all, half held out |
| **E1** | Yes, since the outside review: what is counted when a file lies in two indexes, and whose analyser holds, is said | Nothing |
| **E2** | Yes, since the outside review: the first cursor could not be read back | VD-90. Without B3 the shared memory waits |

## F. The machine (phase 5)

| Step | Builds | Needs | Measure, and reason to stop | Size | Opens |
| --- | --- | --- | --- | --- | --- |
| **F1** | Switch, detection, report, plain table, `adapt_equal.py` | VD-11, VD-12 | `off` byte-equal and not slower | 500 | F2 |
| **F2** | First kernels: `find_byte` and the vector kernel of the form VD-58 chooses (`dot_f32` or `dot_i8`) | F1; VD-58 | 10 % on a named class on a real device. *Stop:* neither phone nor server gains | 400 | F3 |
| **F3** | Threads for builds, `scan`, several indexes | F1; B3, whose budget bounds the threads' memory; for sets E2 | Files and answers equal for 1 to 16 threads; highest memory within budget | 500 | |

## G. Segments (phase 4 step 2): only by [its trigger](small-writes.md#step-2-segments-drawn)

G1 several segments read; G2 removal marks and corrections; G3 merging; G4 the month's test. Needs E1, B2, and a one-way step for those who use it. About 3,000 lines.

## H. The network (phases 6 to 8)

H0 the routing measurement (VQ-03) and a paper trial with the host app (VQ-215), **any time, no product code**; H1 `net/` with two nodes and the simulator (needs E2, VD-59); H2 rights and cards; H3 a circle with a host app; H4 managed devices, trees; H5 a fleet (needs G); H6 stop.

## What I would do first

**Three at a time, by how they touch files:** A0 or A1, C0, and D0 with H0 can start now and meet nowhere. A0 and A1 before A2 (A1 by its gain, or dropped by its stop rule: both count as done). B1 is ready the day the maintainer has chosen; it must not run beside A2's work on `snapshot_open` and `engine` without care, nor beside S6-T48.
Then A2 → C1, C2 (phase 1) → A3, D1, D2, D3 → E1, E2.

**The shortest way to something new for a user:** A1, A2, C1, C2. **To a lighter phone:** B1, B2. **To "one search over all my libraries":** A1, A2, A3, E1, E2: about 2,350 new lines.

**Where phases move against the roadmap:** A1 to A3 are phase 3's ground laid in phase 0, since phases 1 and 2 stand on the same loop; building filters into today's two loops would mean doing it twice.

## Weakest point, by its author

Sizes are guesses by someone who will not write the code, and this project's tasks have usually grown in review. C0 looks small and is not: 160 honest cases are weeks of a careful person's reading or a good deal of an agent's, and all of phase 1 hangs on them.
