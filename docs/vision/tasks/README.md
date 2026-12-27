# The tasks

**Status: Proposed. None is approved.** Some that need no decision and move nothing in the product are filed since 24 Dec 2026: T-04 ([S9-T1](../../tasks/S9-T1.md)), T-08 ([S9-T2](../../tasks/S9-T2.md)), the first two parts of T-10 ([S9-T4](../../tasks/S9-T4.md)), T-13 (its two makers, [S9-T6](../../tasks/S9-T6.md), and its plain walk, [S9-T7](../../tasks/S9-T7.md)), H0 (the count on paper, [S9-T3](../../tasks/S9-T3.md)), T-02 (the comparer of answers, [S9-T11](../../tasks/S9-T11.md)), T-14 (the cutter of indexes, [S9-T14](../../tasks/S9-T14.md)), D0 (the baseline of commerce, [S9-T17](../../tasks/S9-T17.md)) and T-03 (one request through all five doors, [S9-T20](../../tasks/S9-T20.md)) are built and merged. No other task below is started. Part of the [draft vision](../README.md), cut from the [order of work](../design/order.md) and the [test plan](../test-plan/by-step.md) by task S8-T5.

**How far to trust "ready":** it means that the author of the mends of S8-T9 knows of nothing a builder would have to invent. Twice before he and his like said so and a reader found otherwise.

One file is one task. A builder can take a ready one without asking the design's authors, and a tester can test it without asking the builder. F, G and H are only names with reasons: they are cut when their time comes. Tools that a step needs first have files of their own, T-01 to T-14.

**For the maintainer:** the list to read is [waiting on you](#waiting-on-the-maintainer). Everything else on this page is for whoever gives out the work.

## Ready now

No decision is needed and no earlier step is missing. In the order to start them:

| | Task | Why at this place |
| ---: | --- | --- |
| 1 | **C0**, held-out evidence set | It takes longest (40 to 80 hours of a person's reading, a guess), needs no engine, and the whole evidence phase is judged by it. VD-84 is answered (27 Dec 2026), so its freeze waits for no decision; one of its readers is to be a person, and nobody is named |
| 2 | **T-02**, answers compared | Half a day, and eight later tasks lean on "every answer byte-equal" |
| 3 | **T-01**, its first part | The engine's own arithmetic against the specification's vectors. A1 needs it. **It lands with a step that makes the natives again** ([VQ-324](../open-questions.md)) |
| 4 | **T-04**, keeper of held-out cases | C0 needs it when it splits its cases |
| 5 | **T-03**, five doors | A0 moves code behind all doors at once |
| 6 | **A1**, prepared kernel | Small, and A2 stands on it. Not beside S6-T48 |
| 7 | **A0**, interface debts | After T-02 and T-03. Not beside S6-T27 |
| 8 | **D0** with the first half of **T-13** | The number shops are judged by. One builder, one after the other |
| 9 | **T-08**, phone-shaped index | B1's bar is measured on it, and A2's phone figures |
| 10 | **T-09**, **T-11**, **T-10** | Faults, random bytes, older libraries: all three before B1. They may find faults in what is shipped today, which is a reason not to wait. T-11's and T-09's test programs move the natives' digest as T-01's does ([VQ-324](../open-questions.md)); T-10 does not |
| 11 | **T-05**, **T-06** | For A2 and every phone release after it |
| 12 | **T-14**, **H0** | Nobody waits for them yet. H0 is the cheapest work that can stop the dearest |

**Beside each other, up to three builders.** C0, H0, D0, T-08, T-13 and T-14 are scripts and texts: they meet nothing and can run beside anything. These meet and must not:

| Not together | Because both change |
| --- | --- |
| A1 and S6-T48 | `postings.zig`, `filename_field.zig`, `find.zig` |
| A0 and S6-T27 | `abi.zig`, `cli.zig`, `ops/` |
| A0 and C1 | `ops/` |
| A2 and B1a to B1c | `snapshot_open.zig`, `engine.zig` |
| A2 and B3 | `scope.zig`, and the loop's way to its tables |
| B1a to B1c and C1 | `manifest.zig`, `apply.zig` |
| B1a to B1c and T-09 | `publication.zig`, `lifecycle.zig`, `apply.zig` |
| B1a to B1c and B3 | hardly any; but both need the phones and the maintainer |
| T-01 and T-11 | the test steps of `build.zig`: small, whoever is second joins them |
| T-05 and T-06 | the test app |

Work without a file here that is ready too, each a day or less and each an answer some step waits for: the rule for cutting a record (VQ-119, for D1); how wide a coarse step is (VQ-206, for D6); the set of misspellings (D-MISS, for D7). The set of paraphrases (D-PARA, for C4) is larger, like a small C0. Nested caps against one sort (VQ-102, for D5) was run on 24 Dec 2026 ([S9-T12](../../tasks/S9-T12.md)).

## Waiting on the maintainer

Each question once, the one that frees most work first. Lines are guesses and count every step from A0 to E2 that cannot be finished without the answer, also those behind others. The questions in full: [decisions](../decisions.md).

| | Question | Recommended | Frees | Lines behind it |
| ---: | --- | --- | --- | ---: |
| 0 | Is this the direction, and may we design ahead and build by proof? **VD-01, VD-02** | Yes | All below. What stands under "ready now" serves the engine of today as well | all |
| 1 | Do scores come from weights made once (**VD-03**)? Does the title rule stay as a part of its own (**VD-22**)? Does a path prefix leave the weights alone (**VD-50**)? May two results that nearly tie change places once, by rounding (**VD-95**)? By how much may a phone's figure rise (**VD-96**)? | Yes, yes, yes, yes, a tenth | **A2**; behind it A3, C2, C3, C4, D2, D3, D5, D6, D7, E1, E2 | 6,600 |
| 2 | Which form has the waiting list (the choice of S6-T68), and what rides on that one step: **VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86**; does the reader go out one release before the writer (**VD-98**); is a write into a synced folder refused (**VD-97**)? Ten answers, each by itself | The list once in the state file; the table of sections, the reader for a later form, the short record, both refusals, the rules; the reader first; no, a warning | **B1a, B1b, B1c**; behind them B2, C4, D1 to D6 | 6,450 |
| 3 | Does a catalogue live in an index of its own (**VD-57**), and may a field have several values (**VQ-113**)? | Yes; at first no | **D1**; behind it D2 to D6 | 3,450 |
| 4 | Is S7-T5, evidence for language models, approved? | Yes | **C1**; behind it C2, C3 | 1,400 |
| 5 | How are vectors held, how are words and meaning joined (**VD-58, VD-60**), and is CAP-21 approved? | 32-bit numbers; by rank | **C4** | 1,200 |
| 6 | Is evidence a new operation (**VD-54**)? | Yes | **C2**, C3, T-07 | 1,000 |
| 7 | *Answered on 27 Dec 2026:* where do held-out questions lie, and who opens them ([**VD-84**](../decisions.md#taken))? **In the repository** | *Was:* one file outside the repository, with a log | the freeze of **C0**, and so C2 | 1,000 |
| 8 | May the status give counts without names (**VD-53**)? | Yes | **B2**; behind it D4 | 650 |
| 9 | May answers be given with parts missing, if they say so (**VD-04**)? Is a list's cursor tied to the asker's labels and bounded (**VD-90**)? | Yes; yes to both | **E2** | 500 |
| 10 | May a host ask for memory back (**VD-61**)? And, once measured, is there a limit for each question (**VD-85**)? | Yes; yes | **B3** | 400 |
| 11 | Are prices a small file written anew (**VD-56**)? | Yes | **D4** | 250 |
| 12 | Is a margin of ten points enough for "not worse" (**VD-83**), and may one kind of case lose while the whole wins (**VD-99**)? | Yes; yes, but reported | the judgement of C2 | — |
| 13 | Nested caps (**VD-55**)? | Yes, after a run | the last part of D5 | — |

**One more yes, later and by itself:** before B1c is released, on its tester's report. It is the step no phone can take back, but by the one release before it.
**VD-37**, how principle 3 is worded, frees no step of code; the specification cannot be approved without it.
**Much later:** VD-11 and VD-12 (F1); VD-59, VD-07 and the question VQ-310 (H1); VD-05 and VD-06 (H2); VD-16, VD-91, VD-92 and VD-93 (H3); VD-23 and VD-94 (H4); VD-13 (H5).

**Waiting on other work, not on him:** A2, B1a, B3 and T-12 on S6-T48 merged or refused; C2 on what becomes of S6-T27.

## The whole table

Made from the files' own first lines. "Tools first" are files T-. Sizes are product lines and guesses; a tool's lines are test code.

| Step or tool | Task | Ready | Depends on | Tools first | Decisions | Size, a guess | Tests | Phone |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **A0** | [Interface debts paid](A0-interface-debts.md) | yes | — | T-02, T-03 | — | M, 500 | VT-DOOR-01, 02 | no |
| **A1** | [The scoring kernel, prepared once a word](A1-prepared-kernel.md) | yes | — | T-01, T-02 | — | S, 150 | VT-CUT-02; VT-KERN-01, 02, 03; VT-TIME-01 | no |
| **A2** | [The plan, the planner and one scoring loop](A2-plan-and-one-loop.md) | waits for A1, VD-03, VD-22, VD-50, VD-95, VD-96, and S6-T48 merged or refused | A1 | T-01, T-02, T-05, T-06, T-08 | VD-03, VD-22, VD-50, VD-95, VD-96 | L, 900 | VT-PLAN-01, 02, 05, 06, 08, 03, 04, 07; VT-BITS-01, 02; VT-RIGHTS-02, 03; VT-QUAL-04; VT-TIME-02; VT-PHONE-01 | yes |
| **A3** | [One join, with one list](A3-one-join.md) | waits for A2 | A2 | T-01, T-02 | — | M, 300 | VT-LIST-01, 02, 03 | no |
| **B1a** | [The table of sections, and every reader it needs](B1a-section-table-and-readers.md) | waits for the choice of S6-T68, VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86, VD-98, and S6-T48 merged or refused | — | T-10, T-11 | VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86, VD-98 | L, 700 | VT-STORE-05, 06, 10, 20, 21, 08; VT-DOC-03 | no |
| **B1b** | [The waiting list in one place, and a clean-up that reads tables](B1b-one-waiting-list-and-prune.md) | waits for B1a and VD-97 | B1a | T-08, T-09 | VD-97 | M to L, 650 | VT-STORE-04, 07, 11, 10, 23, 24 | no |
| **B1c** | [ONE WAY: the shipped writer uses the new form](B1c-the-switch-one-way.md) | waits for B1a released and on both phones, B1b, and the maintainer's yes to the tester's report | B1a, B1b | T-06, T-08, T-10 | VD-98 | S, 100 | VT-STORE-09, 05, 21, 22, 25; VT-PHONE-01, 02 | yes |
| **B2** | [A file whose bytes stay is not written again](B2-unchanged-files-are-kept.md) | waits for B1c released and read back on a phone, and VD-53 | B1c | T-06, T-08, T-09 | VD-53 | M, 400 | VT-STORE-12, 13, 14; VT-PHONE-01 | yes |
| **B3** | [A host can say how much memory an index keeps, and ask for it back](B3-budgets-and-trim.md) | waits for S6-T48 merged or refused, and VD-61 | — | T-06, T-12 | VD-61, VD-85 | M, 400 | VT-MEM-01, 02, 03, 04, 05; VT-PHONE-01, 03 | yes |
| **C0** | [The held-out evidence set](C0-held-out-evidence-set.md) | yes | — | T-04 | VD-84, answered | L | VT-QUAL-05 | no |
| **C1** | [What was looked at, and filters for files](C1-coverage-and-file-filters.md) | waits for S7-T5 approved | — | T-02 | — | M, 400 | VT-EVID-01, 02, 03; VT-RIGHTS-02 | no |
| **C2** | [The evidence pack, for one question](C2-evidence-pack.md) | waits for A0, A2, C1, C0 frozen, VD-54 | A2, C1, C0, A0 | T-04, T-06, T-07 | VD-54, VD-83, VD-99 | M to L, 700 | VT-EVID-04, 05, 06; VT-QUAL-06; VT-PHONE-01; VT-TIME-02; VT-RIGHTS-02 | yes |
| **C3** | [Several questions in one pack, and a way to insist on completeness](C3-several-questions-all-doors.md) | waits for C2 | C2 | T-03, T-07 | VD-04, VD-54 | M, 300 | VT-DOOR-03; VT-EVID-07; VT-QUAL-07; VT-RIGHTS-02 | no |
| **C4** | [Meaning beside words: vectors brought by the host](C4-host-vectors.md) | waits for B2, A2, VD-58, VD-60, CAP-21's questions O-1 to O-6, and D-PARA | A2, B2 | T-01, T-04, T-06, T-07, T-10 | VD-58, VD-60 | L, 1,200 | VT-VEC-01, 02, 03, 04; VT-QUAL-08; VT-PHONE-01 | yes |
| **D0** | [The baseline of commerce](D0-baseline-of-commerce.md) | yes | — | T-13 | — | S, 100 | VT-QUAL-09; VT-DATA-01 | no |
| **D1** | [Records with declared values](D1-records-and-values.md) | waits for B1c, D0, VD-57, and answers to VQ-113 and VQ-119 | B1c, D0 | T-10, T-11, T-13 | VD-57 | L, 1,200 | VT-VALUE-01, 02, 03; VT-QUAL-10; VT-PHONE-01 | yes |
| **D2** | [Filters and orders](D2-filters-and-orders.md) | waits for A3 and D1 | A3, D1 | T-01, T-05, T-13 | — | M, 600 | VT-VALUE-04, 05; VT-TIME-03 | no |
| **D3** | [Facets: right counts beside each choice](D3-facets.md) | waits for D2 | D2 | T-01, T-06, T-08, T-13 | — | M, 500 | VT-VALUE-06; VT-TIME-04; VT-PHONE-04 | yes |
| **D4** | [A price change writes a small file](D4-prices-in-a-small-file.md) | waits for B2, D1, VD-56 | B2, D1 | T-09, T-13 | VD-56 | S, 250 | VT-VALUE-07 | no |
| **D5** | [One line for a shoe in twelve sizes](D5-groups-and-caps.md) | waits for D3 | D3 | T-13 | VD-55 | M, 400 | VT-VALUE-08, 09 | no |
| **D6** | [The shop's own order, synonyms, placed results](D6-steps-synonyms-placed.md) | waits for D3, and an answer to VQ-206 for its first part | D3 | — | — | M, 500 | VT-VALUE-10; VT-QUAL-11 | no |
| **D7** | [Misspellings that somebody else made too](D7-fuzzy-v2.md) | waits for A2, and the set D-MISS | A2 | T-04 | — | S, 200 | VT-QUAL-12 | no |
| **E1** | [Several indexes, one ranking](E1-several-indexes-one-ranking.md) | waits for A3 | A3 | T-01, T-02, T-05, T-14 | VD-03, VD-22 | M, 500 | VT-SET-01, 02, 03, 04 | no |
| **E2** | [A set of indexes that a host can ask](E2-a-set-for-hosts.md) | waits for E1, A0, VD-04, VD-90 | E1, A0 | T-01, T-03, T-06, T-14 | VD-04, VD-90 | M, 500 | VT-SET-05, 10, 11, 06, 07, 08, 09, 12; VT-TIME-05; VT-PHONE-05 | yes |
| **F1** | [A switch for what the processor can do](F1-the-switch.md) | waits for VD-11, VD-12 | — | — | VD-11, VD-12 | M, 500 | VT-MACH-01, 02, 03 | yes |
| **F2** | [The first two faster kernels](F2-first-kernels.md) | waits for F1, and VD-58 for the vector kernel | F1 | — | VD-58 | M, 400 | VT-MACH-04, 05, 01 | yes |
| **F3** | [Several threads, the same answer](F3-threads.md) | waits for F1, B3 | F1, B3, E2 | — | — | M, 500 | VT-MACH-06, 07; VT-PHONE-01 | yes |
| **G1** | [An index made of several smaller ones, read](G1-several-segments-read.md) | waits for its trigger, E1, B2 | E1, B2 | — | VD-08 | L | VT-SEG-01 | no |
| **G2** | [Removal marks, and counts that stay true](G2-removal-marks.md) | waits for G1 | G1 | — | — | L | VT-SEG-02 | no |
| **G3** | [Putting segments together again](G3-merging-segments.md) | waits for G2 | G2 | — | — | L | VT-SEG-03 | no |
| **G4** | [ONE WAY for those who use it: a month of small changes](G4-a-month-of-changes.md) | waits for G3 | G3 | — | — | M | VT-SEG-04; VT-PHONE-01 | yes |
| **H0** | [Whom not to ask, measured on paper](H0-routing-measured-on-paper.md) | yes | — | — | — | M, 400 | VT-NET-01, 02 | no |
| **H1** | [A node that a simulator can drive](H1-node-and-simulator.md) | waits for E2, H0's numbers, VD-59, and VQ-310 | E2, H0 | — | VD-07, VD-59 | L, 3,000 to 5,000 | VT-NET-03, 04, 05, 06, 07, 23, 24, 25; VT-PHONE-01 | no |
| **H2** | [Rights that travel, and cards](H2-rights-and-cards.md) | waits for H1, VD-05, VD-06 | H1 | — | VD-05, VD-06 | L | VT-NET-08, 09, 10, 11 | no |
| **H3** | [A person's own devices](H3-a-circle-of-own-devices.md) | waits for H2, a host app that carries messages, VQ-109 answered, and F-110 designed | H2 | — | VD-16, VD-91, VD-92, VD-93 | L | VT-NET-12, 13, 14, 15 | yes |
| **H4** | [A thousand managed instances](H4-a-thousand-managed.md) | waits for H3, and 20 machines nobody has | H3 | — | VD-23, VD-94 | L | VT-NET-16, 17 | no |
| **H5** | [A fleet that loses machines every day](H5-a-fleet.md) | waits for H4, G4, VD-13, and a service that says who owns what | H4, G4 | — | VD-13 | L | VT-NET-18, 19, 20, 21, 22 | no |
| **H6** | [Networks of strangers: stop](H6-other-realms.md) | waits for two independent parties who ask for it | H5 | — | — | not estimated | none | no |
| **T-01** | [The engine runs the specification's vectors](T-01-vector-runner.md) | yes | — | — | — | S, 150 | its own | no |
| **T-02** | [Whole answers of two builds, compared](T-02-answer-comparer.md) | yes | — | — | — | S, 200 | its own | no |
| **T-03** | [One request through all five doors](T-03-doors-in-parallel.md) | yes | — | T-02 | — | M, 300 | its own | no |
| **T-04** | [The keeper of held-out cases](T-04-held-out-keeper.md) | yes | — | — | VD-84, answered | S, 250 | its own | no |
| **T-05** | [One digest of score bits for each machine](T-05-digest-of-bits.md) | yes | — | — | — | S, 150 | its own | yes |
| **T-06** | [The four figures of a phone](T-06-phone-measures.md) | yes | — | T-08, T-05 | — | S, 250 | its own | yes |
| **T-07** | [The scorer of evidence packs](T-07-evidence-scorer.md) | waits for VD-54 | — | T-04 | VD-54 | S, 250 | its own | no |
| **T-08** | [An index shaped like the phone's](T-08-phone-shaped-index.md) | yes | — | — | — | S, 200 | its own | no |
| **T-09** | [A fault at every step of a publish](T-09-faults-for-kept-files.md) | yes, for today's publishing | — | — | — | M, 400 | its own | no |
| **T-10** | [The last six libraries, and one that knows one kind less](T-10-older-libraries.md) | yes, for the keeper of older libraries | — | — | — | S, 100 | its own | no |
| **T-11** | [Random bytes for every reader](T-11-fuzzers.md) | yes, on today's readers | — | — | — | M, 300 | its own | no |
| **T-12** | [Bytes by owner, and pressure from trimming](T-12-counting-allocator.md) | waits for S6-T48 merged or refused, since it counts what that task keeps | — | — | — | S, 200 | its own | no |
| **T-13** | [Catalogues, and a plain walk over them](T-13-catalogues-and-plain-walk.md) | yes for the maker of D-CAT | — | — | — | M, 500 | its own | no |
| **T-14** | [One collection, cut into many indexes](T-14-cutter-of-indexes.md) | yes, though nothing uses it before E1 | — | T-02 | — | S, 200 | its own | no |

## What can run first, second, third

By needs alone, as if every decision were there and every tool built:

1. A0, A1, B1a, B3, C0, C1, D0, F1, H0
2. A2, B1b, F2
3. A3, B1c, C2, D7
4. B2, C3, D1, E1
5. C4, D2, D4, E2, G1
6. D3, F3, G2, H1
7. D5, D6, G3, H2
8. G4, H3
9. H4
10. H5
11. H6

The longest line to a whole shop: B1a, B1b, B1c, D1, D2, D3, D5. To several indexes: A1, A2, A3, E1, E2. To evidence: A1, A2, C2, C3, with C0 beside it all the time.

### The first three batches of three

- **Batch 1: C0, T-02, T-01 (first part).** C0 because it is the longest and nobody can hurry it. The other two because every later promise, "the same answers, to the last bit", needs somebody to look, and today nobody can in one command. They meet nowhere.
- **Batch 2: T-04, T-03, A1.** T-04 before C0 splits its cases. T-03 so that A0 can start. A1 is the first change of the engine and a small one: it tries the way of working (builder, stop point, tester) where little can break. If S6-T48 is not settled, **T-05** takes A1's place.
- **Batch 3: A0, D0 with T-13's first half, T-08.** A0 is only moving; T-08 is due before B1 and A2; D0 is a number that needs nobody.

After that T-09, T-10 and T-11 together, so that B1a finds its tools the day the maintainer has answered, and A2 as soon as its five answers are there. C0's first parts run on beside all of these; its hands are not the builders'.

## How large it all is

**Guesses, added up;** no figure here was measured, and this project's tasks have more often grown than shrunk.

| Part | Product lines | Beside it |
| --- | ---: | --- |
| A, the ruler (phase 0) | 1,850, of which 500 only move | 500 lines go away |
| B, store and handle (phase 4, step 1) | 2,200 | two phones, twice |
| C, evidence (phase 1) | 2,600 | 40 to 80 hours of reading; D-PARA |
| D, shops (phase 2) | 3,650 | a real catalogue that nobody has |
| E, several indexes (phase 3) | 1,000 to 1,150 | |
| **A to E** | **about 11,300** | |
| Tools T-01 to T-14 | none | about 3,500 lines of tests and scripts now, over 4,000 by the end |
| F, the machine (phase 5) | 1,400 | a server |
| G, segments (phase 4, step 2) | 3,000 | only if a real library asks for it |
| H, the network (phases 6 to 8) | 3,000 to 5,000 for its first three steps | a simulator of 1,500 to 2,500; the rest is not estimated |

## Found on the way

Small things that belong to no step:

- **The Kelvin sign** ([VQ-300](../open-questions.md)). For the ending of a name the Python reference folds letters by Unicode and the engine only A to Z, so a file whose ending `.markdown` is written with the sign U+212A for its k is Markdown for one and plain text for the other. The specification means the engine's reading. **A small task for the reference and its tests:** `chunker_for_path` in `src/search_platform/core.py`, about five lines and two tests; no engine, no version. **Done as [S9-T5](../../tasks/S9-T5.md), 24 Dec 2026;** the vector with such a name stands: V-CUT-060 ([S9-T8](../../tasks/S9-T8.md)), which found the same fault in the specification's model, mended there.
- **28 letters fold differently in the reference and the engine.** Found by the tester of S9-T5. In the words of names and texts the reference's `simple_fold` lowers a letter whose full fold is longer than one letter; the engine leaves it as it is. They are U+1E9E, the capital sharp s, and 27 Greek capitals. A file named with the capital sharp s is not found by the engine under the small one (run); the Greek letters were read from the rule that makes the engine's table, not run. **Which side moves is the maintainer's:** if the engine does, the words of such files change in every index.
- **An import publishes over a folder of a newer format.** Found by the tester of [S9-T4](../../tasks/S9-T4.md). A folder whose `MANIFEST` none of today's libraries can read (an unknown flag or magic, checksums right) is refused and left untouched by `ss_open`, `ss_apply_changes` and `ss_index_folder`. `ss_import_json` with a number above the folder's highest publishes: `MANIFEST` is replaced and the newer generation is no longer reachable. The header says a `MANIFEST` that cannot be decoded counts as absent. The six libraries 0.13.19 to 0.13.24 all do it, and those shipped cannot be changed; so the first format step (B1a) cannot rest on "an older library leaves the folder alone" for this call. **What a newer engine does about it is the maintainer's.**
- **A new Zig test moves the digest of the shipped libraries** ([VQ-324](../open-questions.md)). Found at the filing of the next tools, 24 Dec 2026. `bindings/dart/search_simpli/tool/source_digest.py` takes `zig/build.zig` and every file under `zig/src` whose name does not end in `_test.zig`, so a new test root (T-01, T-11), or a line in `zig/src/tests/root.zig` that takes a new test file in, changes the digest, and `tests/test_native_freshness.py` fails until the three natives are made again. T-01's acceptance 4 ("the source digest of the natives is the same") cannot hold as written. Until the question is answered such a tool lands together with a step that makes the natives anyway.
- **An underline is used once.** Found here; SPEC-PASS-11 says it now, with V-CUT-058 and 059 (S8-T8).
- **`find` takes a cursor of another question.** Its cursor holds the generation and a place ([`find.zig`](../../../zig/src/core/find.zig), `parseCursor`), so page two of one question, sent with another, gives a page of the other without a word. `scan` refuses such a cursor by a hash of the request. **A small task for the engine of today,** outside this vision; the cursor's form changes, so the maintainer is asked.
- **37 more vectors for part 13** were written here and stand in `docs/vision/spec/vectors/passages.json` now, as V-CUT-018 to V-CUT-054 (S8-T8).

## Rules for every task

A builder and a tester read this once; the files below do not repeat it.

- **A draft becomes a task** when the orchestrator files it in `docs/tasks/` under a series id. The draft is its first text; rulings, Report and Test are added there.
- **Hands.** Builder: Sonnet 5.6, in a worktree and branch of its own. Tester: one Opus 5.6, who starts from the commit and the file, not from the builder's words. The orchestrator rules at the stop points, reviews and merges. Only the orchestrator touches a phone. How it runs: [ROLES](../../process/ROLES.md).
- **A stop point** means: write the figures into the Report, push, end the turn, and wait for rulings.
- **Checks** are those of [CONTRIBUTING](../../../CONTRIBUTING.md): the Python and Zig suites in Debug and `ReleaseFast`, layers, test counts, requirements, home paths. VT-DOC-01, VT-DOC-02 and VT-QUAL-01 pass beside every step's own tests, and so does every test of an earlier step.
- **Time** is judged by the five-run rule: five gated runs on a quiet machine, orders written down before the first, `main` built twice as a control, a control with moved code, the load recorded. A cell fails only if the median difference is at least the larger of 0.010 ms and 1 %, and exceeds that of every control by as much. A failed cell is run once more.
- **Memory** is the physical footprint of the process (`proc_pid_rusage`, `ri_phys_footprint`), never the engine's own count of itself.
- **A Mac's figure is never written as a phone's.**
- **A shipped change of `zig/src`** brings new natives and a new package number. The number, and every format, contract, option and exported name, is the maintainer's to grant. A task names what it moves; anything it does not name is a reason to stop.
- **What is claimed is measured**, and every document that describes the changed thing is changed in the same task.
- **Sizes are guesses** in product lines, tests not counted: S under 300, M to 700, L above.
- **Names in a "What" are today's**, looked up in `main` at package 0.13.24. Line numbers are left out because they move. Names marked *new* do not exist yet and are the design's proposal.
