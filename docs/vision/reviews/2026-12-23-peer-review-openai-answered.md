**Answered; a second outside reading followed.** State at 24 Dec 2026: every finding has a ruling and a mend or an open row; the mended texts are on `main` as Proposed documents since merge `8959af22`; the review itself (pull request 33) and this answer are on `main` since 24 Dec 2026. The second reading arrived as pull request 34 and is [answered](2026-12-24-research-design-extension-answered.md).

# The outside peer review answered, finding by finding

**What this is.** The authors' answer to [the outside peer review](2026-12-23-peer-review-openai.md) of 23 December 2026 (pull request 33; 41 findings; verdict "not fit" to cut build tasks until the High findings are mended). [Governance](../governance.md#5-how-to-dispute-or-propose) says a review is never edited afterwards and every number is answered, as corrected (where) or disputed. This file is that answer. The review itself is unchanged.

**Who.** Rulings: the orchestrator (Claude Fable 5.2). Verification of every finding by running or reading: Claude Opus 5.6, [here](../../reviews/2026-12-23-pr-33-peer-review-of-the-vision-verified.md). Mends: Claude Opus 5.6 authors in the tasks named in each row. All three are one vendor's models and the reviewed texts were written by the same, so our agreement with ourselves counts for little. What counts is what was run. **The reviewer is asked to read again.**

**The verdict is accepted.** Of 41 findings, 32 were confirmed as written, 8 in part, 1 could not be checked; none fell. Nine single statements inside findings did not hold; they are listed [below](#statements-we-do-not-accept) with the ground, so that the reviewer can dispute them. The orchestrator ran the review's own scripts for H01 and H16 again and got its results (H01: the pair changes places with 23 units between the old gap and the new, against a promised 4).

**What may start.** By [the tasks' index](../tasks/README.md), as it stands after the mends: A0, A1, D0, H0, and C0 up to its freeze. Every other step names what it waits for, and most wait for the maintainer. Nothing was built: no engine code changed.

**What was run on this branch by the orchestrator** (Python 3.9.6): the five `tests/test_vision_*.py` modules, 91 tests, OK, 1 skipped (the long retention search, run by itself earlier: about 2.5 million sequences, nothing found); the whole Python suite of the repository on `task/S8-T9` at `080874ac`, 1,092 tests, OK, 2 skipped; the verifier's probes against the reference model before and after the specification's mends (each fault that was accepted or crashed is now refused by name); the review's own script for H16 (now refused: "not one answer, or silence, for each child that was asked"). The repository's check for private paths fails on this branch for one reason only: line 414 of the review's own file.

**How to read a row.** *Verified* is the verifier's result. *What is done* is the ruling: the smallest mend that makes the statement true or checkable; where the mend needs the maintainer's word it is written on a recommendation, marked as a working assumption, and entered as a decision. *Where* gives the file and heading under `docs/vision/`, or the rule. *State* says what is done and what is left open.


## High

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| H01 | Confirmed, and worse than stated | The sentence "order changes only within 4 units" goes, in all five places and in task A2. In its place: the causes taken one at a time (groups in place, title order, logarithm, tie inside a file); every pair that changes places listed with cause, both gaps and number of parts; for the order of adding the proved bound `2(n − 1)` units, with the proof in the design; an allowance for each other cause fixed before the first run; stop on a pair no cause explains or a judged question worse. **For the maintainer:** is a change of order by rounding accepted once, however long the question | `design/plan-and-scoring.md`, "How far a score moves, and how far it may" (the proof is there) and "How it is proven", 2; `design/order.md`, table A, row A2; `test-plan/by-step.md`, A2, VT-PLAN-04, 07, 08; VD-95 | **Done** |
| H02 | In part | Under a filter by path, prefix, exact paths or time the count of files not read is unknown and the answer is not complete, unless the root's count is 0; `require_complete` fails closed; old text of a file now unreadable says so. One entry a file (the review's larger mend) is written as a question with its cost in bytes. *Not accepted:* a file with stricter labels inside a visible root's count; it cannot occur today | `design/evidence.md`, "What the index stores of files it did not search"; `test-plan/by-step.md`, C1, VT-EVID-01, 02; VQ-321 | **Done**. An entry for each file stays an open question |
| H03 | Confirmed: the pseudocode frees a table another thread reads | `take` as the prose has it; bytes reserved in one counter before a table is made, given back on failure; a test with fixed steps; a trim reports what is still lent | `design/memory-and-handle.md`, "Take, give and drop"; `test-plan/by-step.md`, B3, VT-MEM-05 (new), VT-MEM-02 | **Done** |
| H04 | Confirmed | The canonical form is hashed and never sent; the cursor's text is ordinary JSON; `k` is part of the plan and fixed over pages; a cursor carries a digest of the labels it was made under and is refused under others | SPEC-MSG-07, SPEC-PLAN-21; `design/several-indexes.md`, "Pages" and "The calls"; VT-SET-07, 10; VD-90 | **Done** |
| H05 | Confirmed | The pack becomes rules that cannot be read two ways: when `max_passages` ends it; a pick that touches two chosen pieces; a line longer than the limit (no text, counted as left out); what a byte count includes; ties; when the tries begin again; what `also_in` holds. A worked case with numbers for each | `design/evidence.md`, "The packing, in rules that have one reading", "What a byte count holds", "What `also_in` holds", "Worked cases" | **Done** |
| H06 | Confirmed: a count of −1 passes the cap, a list crashes the model | Name and count typed and bounded in the schema and in `check_plan`; no groups without a cap; the model never raises on a message, and part 8 says a receiver MUST answer `invalid` | SPEC-PLAN-21, new SPEC-MSG-21; `spec/schemas/search.schema.json`; a test that breaks every type of message at every place | **Done** |
| H07 | Confirmed | One identity for a whole number in filter, hash, group and facet, however it was spelled; said in SPEC-PLAN-17 and SPEC-MERGE-15 | SPEC-PLAN-17, SPEC-MERGE-15; the model's `group_of` and facets | **Done** |
| H08 | Confirmed, all six kinds of false answer accepted | `check_answer` refuses each; checks that need the plan or the cover live in a second function that gets them; a false child makes its own part `invalid` and leaves its siblings' hits standing | New SPEC-ANSWER-19 and 20, SPEC-MERGE-18; 18 `V-CHILD` vectors; the model's `check_answer_to` | **Done**, as far as a parent can see |
| H09 | Confirmed | The promise of equal lists names `beat`. The review's case is added as a vector | SPEC-ANSWER-13; V-BEAT-001 and 002 | **Done** |
| H10 | Confirmed; Medium by the verifier's weight | A1 is judged on the three host builds; the phone-shaped index and its tool come before A2; the cutter comparison gets a tool or leaves A0; the traceability test now refuses a tool whose first user comes before it | `test-plan/by-step.md`, A1, VT-KERN-01 and VT-CUT-02; `test-plan/to-build.md`, "In the order they are needed"; a check in `tests/test_vision_traceability.py` | **Done** |
| H11 | In part | Every line of a pack is checked against the files this asker may see, by a check that shares nothing with retrieval; a rule for cases that have no answer; the rights test runs again when the pack exists; `also_in` never names a copy the asker may not see. *Not accepted:* allowed text beside a hidden line of the same file (labels belong to files) | `test-plan/by-step.md`, C2, VT-EVID-04, and C3, VT-QUAL-07; `test-plan/data.md`, "A case without an answer"; `tasks/T-07-evidence-scorer.md` | **Done** |
| H12 | Confirmed | First half: the rule for older generations is replaced by nine rules that run as a model in the repository's checks (`tests/test_vision_retention_model.py`; about 2.5 million sequences, nothing found; the old rules fail in seven ways). Second half: one table for the waiting-list kinds, missing, damaged and unknown form against open, search, listing and update | `design/store.md`, section 2a and "A lost or damaged list"; `tests/test_vision_retention_model.py`; `test-plan/by-step.md`, B1, VT-STORE-10 | **Done** |
| H13 | Confirmed | The generation-number guard is gone; the guard is length and checksum against the entry, and a derived kind carries the checksums of the files it was made from. The review's planted case joins the store's tests | `design/store.md`, section 2a; `test-plan/by-step.md`, B1, VT-STORE-06 | **Done** |
| H14 | Confirmed; due before the network steps | `erased` is answered only when no retained generation and no open handle holds the document; until then "pending", with the reason. Marked open in the design before H3. **For the maintainer:** may an erasure end or wait for running questions | SPEC-RIGHTS-14; `design/instance-among-others.md`, "Copies and their age" and "Open, and not designed here"; F-110, VD-92 | The rule is done; the design is **said to be open, before H3** |
| H15 | Confirmed: 1,001 receivers are refused | The limit is said as a rule now: at most 1,000 receivers to one right, a cover within one message; a wider question is *not designed in this version*. The project's own thousand-instance test is put right. **For the maintainer:** anything larger | New SPEC-RIGHTS-19; `distributed-search.md`, section 2; `architecture.md`, section 6; `gap-and-roadmap.md`, "Phase 7"; F-111, VD-94, VQ-311 | The limit is said; anything wider is **open, not designed** |
| H16 | Confirmed | The model's `merge` refuses parts and covers of unequal number, a partition outside its cover, a partition twice. What a parent cannot verify is said in SPEC-MERGE-08. **For the maintainer, with the network steps:** a list of states for each assigned partition | SPEC-MERGE-08 and the model's `merge`; `design/instance-among-others.md`, "Open, and not designed here"; VT-NET-11; F-112, VQ-310 | The model is mended; the list of states is **open, before H1** |
| H17 | In part; Medium by the verifier's weight | `find` over several indexes is one list after another and is said to be; the test compares sets; the sentence about "all other operations" is corrected from the source. *Not accepted:* that copies in separate indexes change totals | `design/today-and-later.md`, "The rule" and "Every operation"; `test-plan/by-step.md`, E2, VT-SET-12 | **Done**, the half that holds |

## Medium

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| M01 | Confirmed | A check of each `must` group at the passage; the widths of the plan's fields as limits, each refused by name; "one `b` until D1" said; the local plan and the message's plan told apart | `design/plan-and-scoring.md`, "The plan, in memory" and "The kernel", step 4; VQ-320 | **Done**. One departure: the plan keeps a `b` for each field, since 98 vectors use fields with different `b` |
| M02 | Confirmed | The engine's own logarithm becomes an algorithm that was run: written in Python as a test in the repository, constants printed as hexadecimal, its largest error stated; the rule claims no more than was reached | `design/plan-and-scoring.md`, "Making a plan" and "The logarithm"; `tests/test_vision_own_logarithm.py`; VT-BITS-02 | **Done**: the nearest binary32 number for all 276,824,065 arguments of a weight, run once in C on one machine; no Zig form yet, x86-64 not run |
| M03 | In part | Counts are of stored copies; the first open part names analyser and cutter; a test with copies. *Not accepted:* the hash widths differ | `design/several-indexes.md`, "One plan"; `test-plan/by-step.md`, E1, VT-SET-01 | **Done** |
| M04 | Confirmed | One stop rule for A1 in all three places; "A1 dropped, it comes with A2" counts as A1 done | `design/order.md`, table A, row A1; `design/plan-and-scoring.md`, "How it is proven", 1; `test-plan/by-step.md`, A1, "Measure" | **Done** |
| M05 | In part | The limit is for one question and a host multiplies it; the default is not a number yet. *Not accepted:* a set gives each index a whole question's budget. **For the maintainer:** the default (VD-85) | `design/memory-and-handle.md`, "Three kinds of memory, each with an owner"; VD-85 | **Done** by saying it; the number is the maintainer's |
| M06 | In part | Each kind of case and Tamil reported apart; a second baseline with neighbours at equal bytes. **For the maintainer:** a gate on one kind | `test-plan/data.md`, "D-EVID in detail"; `test-plan/by-step.md`, C2, VT-QUAL-06; VD-99 | **Done**: reported apart, no gate |
| M07 | In part | The limit of whole numbers holds for the value however written; a whole field is made whole on reading; a number the parser cannot take is `invalid`, not an exception | SPEC-MSG-05; the model's `read_json` | **Done**. The 5,000-digit case ran on Python 3.9 only |
| M08 | Confirmed | Part 8 says the schemas are not the whole check and names the checks beside them; the vectors a schema passes and the specification refuses are listed | Part 8; the list in `spec/vectors/README.md`, held complete by a test | **Done** |
| M09 | Confirmed | An empty page has no cursor; `direction` and `step` are refused where they mean nothing; one score entry in an order | SPEC-PLAN-15, SPEC-MERGE-02 and 09 | **Done** |
| M10 | Confirmed | The cutter is chosen from the declared kind or the ending of the *name*, before a key is made | SPEC-PASS-02; `cut_as` in `changed`; VD-93 | **Done** |
| M11 | Confirmed | Between the two marks of agreement: mend the rules of judging, draw 40 new cases, once; the persons named alike in both files. **For the maintainer:** moving a mark | `test-plan/data.md`, "D-EVID in detail", step 3 and "The hands"; `test-plan/by-step.md`, C0 | **Done** |
| M12 | Confirmed | The phone's rule compares medians, shows smallest and largest, and the table of steps read on a phone agrees with the order of work. **For the maintainer:** the share | `test-plan/README.md`, "Phones: working definitions"; VD-96 | **Done**; the share (a tenth) is a working assumption |
| M13 | Confirmed; Low by the verifier's weight | The two slips mended; the comparison of each test's step and layer with its definition joins the traceability test | `test-plan/by-step.md`, A3, VT-LIST-02; `test-plan/not-testable-yet.md`; three checks in `tests/test_vision_traceability.py` | **Done** |
| M14 | Confirmed; Low by the verifier's weight | Two rows, due at H1 | `test-plan/by-step.md`, H1, VT-NET-24 and 25 (new); `test-plan/by-rule.md`, SPEC-SCOPE-05, SPEC-MSG-20 | **Done** |
| M15 | In part | At the limit, one over, and two questions at once; the counter of opened lists at A2. *Not accepted:* that a plan's limits are first tried at H1 | `test-plan/by-step.md`, B3, VT-MEM-03, and A2, VT-PLAN-01 | **Done**, the half that holds |
| M16 | Confirmed | After a restart without contact the age is unknown and passes no `max_age`. **For the maintainer:** the form of "unknown" | SPEC-RIGHTS-11 and 12; `design/instance-among-others.md`, "Copies and their age"; F-113, VD-91 | The rule is done; the design is **said to be open, before H3** |
| M17 | Confirmed | The warning about a synced folder stands in the report of a write too; the case is a row in the failure register and an open question. **For the maintainer:** whether such a write is refused | `design/moving-an-index.md`, "An index folder that is synced or backed up"; VT-STORE-24 (new); F-105, VQ-304, VD-97 | **Done**. The status half reaches a phone app only with the step that gives `ss_open_with` an option |
| M18 | Confirmed | The texts follow the source: the mode `vector` on an index without vectors answers nothing, only `hybrid` falls back to words. **For the maintainer:** the refusal of VD-81, widened to the mode | `spec/conformance-of-today.md`; `design/store.md`, "1. A table of sections"; VT-STORE-21, VT-VEC-03; VD-81 widened | **Done** |
| M19 | Confirmed | A set stays in the isolate that made it; "as today" goes | `design/today-and-later.md`, "The Dart package" | **Done** |

## Low

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| L01 | Confirmed | "for new kinds" | `design/README.md`, first table | **Done** |
| L02 | Confirmed | `truncated`: not every file was indexed in full | `spec/conformance-of-today.md` | **Done** |
| L03 | Confirmed | Cosine: three running sums, with a second way in `f64` | `spec/conformance-of-today.md`; `decisions.md`, VD-58 | **Done** |
| L04 | Confirmed | "inside one index" | `design/several-indexes.md`, "The leaf's list"; `design/today-and-later.md`, "Every operation" | **Done** |
| L05 | Could not be checked (an outside source, no network) | The sentence in `research.md` is narrowed to what the review says the source allows, and says the source was not opened by us | `research.md`, section 6, "Taken" | **Narrowed**; we could not open the source, and the text says so |

## Statements we do not accept

Each was run or read by the verifier; the ground is in its file under the finding's number. The reviewer may dispute any of them.

1. **H02:** a file with stricter labels inside a visible root's count of unread files. The walk that counts knows only the root's labels; labels for one file come from a host through `apply_changes`, which never reports such a file.
2. **H11:** allowed text beside a hidden line of the same file. Labels belong to files, and pieces join only inside one file.
3. **H17 and claim 26:** copies in separate indexes change totals or what is joined. Only passages with an equal path that overlap in lines are joined, and the path carries the root.
4. **M03:** the hash of 16 bytes differs from the specification's. Sixteen bytes are its 32 digits.
5. **M05:** a set lets each of its indexes use a whole question's budget. One bounded allocator serves the whole question.
6. **M07:** the crash on a number of 5,000 digits was not reproduced on Python 3.9.6. By reading, it does happen on newer versions, and the mend covers it.
7. **M15:** a plan's limits are first tried at H1. Two of them run as vectors at A2.
8. **Audit row PLAN-21:** the cursor cases it calls missing exist as vectors (a group twice, a null score, a vector). What H06 adds was missing.
9. **Audit row DATA-18:** the test it doubts would catch the fault.

Four weights are lowered by the verifier and we follow it: H10 and H17 to Medium, M13 and M14 to Low. H14 and H15 are High for the network steps and hold up no step before them.

## The review's claims about today's engine

| Claim | Review | Ours | What is done |
| ---: | --- | --- | --- |
| 1 | Wrong | Wrong: the mode `vector` without vectors answers nothing; only `hybrid` falls back to words. Our second reading had the same error | Corrected in the conformance table and the design (M18) |
| 13 | Wrong | Incomplete more than wrong: three sums in `f32`, a second way in `f64` | Corrected (L03) |
| 15 | Wrong | Wrong: `truncated` means a visible file was not indexed in full | Corrected (L02) |
| 26 | Wrong | Wrong as to order (score, then root, path, line); its half about copies does not hold | Corrected (H17) |
| 29 | Wrong | Wrong: handles cannot cross an isolate today | Corrected (M19) |
| 30 | Wrong | Wrong only without its condition | Corrected (L04) |

Twelve of the claims the review calls right were opened again in the source; all twelve are right.

## Its audits

The pattern it found is right: the table by rule promises what a test's own definition does not say. For every row it or the verifier calls Partial or No, the promise moves into the test's definition, or is struck ([S8-T9](../../tasks/S8-T9.md), its Report, "The audits"). Done for the verifier's twenty rows (nineteen closed by a case in `test-plan/by-step.md`, one needed none) and for ten more the review calls Partial; F-09 is left, since its cost in ranking is an open question and no gate. **Not answered:** most of the review's remarks on whole steps in its table of steps, such as tail latency at E2, a power cut beside a killed process at B1, and facets over parts at D3. They are neither refuted nor taken; a second reading may hold them.

## What the verification found beyond the review

| Found | What is done | Where |
| --- | --- | --- |
| A cursor can be larger than a message (3.0 MB with 1,000 long keys) | SPEC-MERGE-17 bounds its bytes; a list whose next cursor would be longer ends there and says why | [S8-T8](../../tasks/S8-T8.md) ruling 8 |
| A table that is always in use is never freed by a trim | Said in the design; the memory test measures after the threads have stopped | [S8-T9](../../tasks/S8-T9.md), group 5 |
| The project's own thousand-instance test leaves no room in the right for one merger | The test is put right | S8-T9, group 9 |
| The model contradicts itself on 1 and 1.0 (one filter value and hash, two groups) | With H07 | S8-T8 ruling 2 |
| The design's "last bit or two" is too small from five words on | With H01 | S8-T9, group 2 |
| Today's `find` cursor accepts another question; `scan`'s refuses it | A small task for today's engine, apart from the vision; noted in `tasks/README.md`, "Found on the way"; not yet filed | |
| *Found by the authors while mending:* rounding can turn which passage of a file is best, and then the title's whole part moves to another passage (1,278 to 5,046 times in 20 million made pairs) | Files and passages are compared apart in A2's measure | `design/plan-and-scoring.md`, "How far a score moves, and how far it may" |
| *Found by the authors while mending:* a child may state a bound below the plan's own, and an answer then says wrongly that nothing missing could change it | Refused (SPEC-ANSWER-14, V-CHILD-018); three older vectors changed their basis to a card. With a part missing, `no` can now be said only as of cards | [S8-T8](../../tasks/S8-T8.md), follow-up, 17 |
| *Found by the authors while mending:* the project's million-leaf counting test broke the limit of 1,000 too | It runs without the check of the right and says that it shows counting and memory only | `test-plan/by-step.md`, VT-NET-07 |

## For the maintainer

None of these is taken. Each is a row in [the decisions](../decisions.md) with a recommendation, what was refused and what "no" costs.

- **Before A2:** whether a change of order by rounding is accepted once (H01, VD-95); the share a phone's figure may rise (M12, VD-96; written as a tenth).
- **Before B1:** the refusal of vector questions an index cannot answer, widened to the mode (M18, VD-81); whether a write into a folder named as synced is refused (M17, VD-97; written as: warn); whether the reader goes out one release before the writer (VD-98; written as: yes).
- **Before B3:** the default limit of memory (M05, VD-85).
- **Before C0 is frozen and C2 judged:** its marks of agreement, and a gate for each kind of case and for Tamil (M11, M06, VD-99; written as: report, no gate).
- **Before E2:** a cursor tied to the asker's labels and bounded at 262,144 bytes, a choice and no measurement (H04, VD-90).
- **With the network steps:** erasure against kept generations and open handles (H14, VD-92); questions wider than 1,000 receivers (H15, VD-94, VQ-311); a list of states for each assigned partition (H16, VQ-310); the form of an unknown age (M16, VD-91); how a document says how it was cut (M10, VD-93).
- **The review's own six questions** are put to him as it wrote them; none is answered yet.

## What a second reading should look at

1. The rows marked done, against the file and heading each names. The tasks' Reports ([S8-T7](../../tasks/S8-T7.md), [S8-T8](../../tasks/S8-T8.md), [S8-T9](../../tasks/S8-T9.md)) say what each author ran, read in part, and is least sure of.
2. The nine statements above, if the reviewer still holds them.
3. H01's new measure and its proof, the allowances for the title and the logarithm (called "safe and not tight" by their author), and M02's algorithm, which the authors could check only against themselves.
4. The lending of tables (H03) and the packing rules (H05): each was run as a model by its one author, and neither model is in the repository.
5. The retention model: it knows nothing of two writers, of a file system that keeps a later rename and loses an earlier one, or of Windows.
6. Whether the index's "ready" is true: could a builder with only A0's, A1's, D0's or C0's task file and the documents it links build the step and know when it is done.
7. Anything this answer calls corrected that is not.

## Not done here

No engine code was changed by any of this; these are documents, a reference model, schemas, vectors and the checks that hold them together. The pull request of the review is not merged: one link at its line 414 trips the repository's check for private paths (a folder named `home` followed by a short name in a web address), and by governance only its author changes it; writing that folder's first letter as `%68` passes.
