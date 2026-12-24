**NOT YET READY FOR A SECOND READING.** State at 23 Dec 2026, 23:17 EST: every finding has a ruling and a task; 3 are mended and on a branch, the rest are being written. The first line of this file changes when they are in.

# The outside peer review answered, finding by finding

**What this is.** The authors' answer to [the outside peer review](2026-12-23-peer-review-openai.md) of 23 December 2026 (pull request 33; 41 findings; verdict "not fit" to cut build tasks until the High findings are mended). [Governance](../governance.md#5-how-to-dispute-or-propose) says a review is never edited afterwards and every number is answered, as corrected (where) or disputed. This file is that answer. The review itself is unchanged.

**Who.** Rulings: the orchestrator (Claude Fable 5.2). Verification of every finding by running or reading: Claude Opus 5.6, [here](../../reviews/2026-12-23-pr-33-peer-review-of-the-vision-verified.md). Mends: Claude Opus 5.6 authors in the tasks named in each row. All three are one vendor's models and the reviewed texts were written by the same, so our agreement with ourselves counts for little. What counts is what was run. **The reviewer is asked to read again** when the first line says so.

**The verdict is accepted.** Of 41 findings, 32 were confirmed as written, 8 in part, 1 could not be checked; none fell. Nine single statements inside findings did not hold; they are listed [below](#statements-we-do-not-accept) with the ground, so that the reviewer can dispute them. The orchestrator ran the review's own scripts for H01 and H16 again and got its results (H01: the pair changes places with 23 units between the old gap and the new, against a promised 4).

**Until the mends are merged, no build task past A0, D0, H0 and the open half of C0 may start.** A1 waits for group 1 below, which is pushed.

**How to read a row.** *Verified* is the verifier's result. *What is done* is the ruling: the smallest mend that makes the statement true or checkable; where the mend needs the maintainer's word it is written on a recommendation, marked as a working assumption, and entered as a decision. *State* is one of: done; first text pushed, not yet reviewed; being written.

## High

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| H01 | Confirmed, and worse than stated | The sentence "order changes only within 4 units" goes, in all five places and in task A2. In its place: the causes taken one at a time (groups in place, title order, logarithm, tie inside a file); every pair that changes places listed with cause, both gaps and number of parts; for the order of adding the proved bound `2(n − 1)` units, with the proof in the design; an allowance for each other cause fixed before the first run; stop on a pair no cause explains or a judged question worse. **For the maintainer:** is a change of order by rounding accepted once, however long the question | [S8-T9](../../tasks/S8-T9.md), group 2 | being written |
| H02 | In part | Under a filter by path, prefix, exact paths or time the count of files not read is unknown and the answer is not complete, unless the root's count is 0; `require_complete` fails closed; old text of a file now unreadable says so. One entry a file (the review's larger mend) is written as a question with its cost in bytes. *Not accepted:* a file with stricter labels inside a visible root's count; it cannot occur today | [S8-T9](../../tasks/S8-T9.md), group 4 | being written |
| H03 | Confirmed: the pseudocode frees a table another thread reads | `take` as the prose has it; bytes reserved in one counter before a table is made, given back on failure; a test with fixed steps; a trim reports what is still lent | [S8-T9](../../tasks/S8-T9.md), group 5 | being written |
| H04 | Confirmed | The canonical form is hashed and never sent; the cursor's text is ordinary JSON; `k` is part of the plan and fixed over pages; a cursor carries a digest of the labels it was made under and is refused under others | [S8-T8](../../tasks/S8-T8.md) ruling 9; [S8-T9](../../tasks/S8-T9.md), group 7 | being written |
| H05 | Confirmed | The pack becomes rules that cannot be read two ways: when `max_passages` ends it; a pick that touches two chosen pieces; a line longer than the limit (no text, counted as left out); what a byte count includes; ties; when the tries begin again; what `also_in` holds. A worked case with numbers for each | [S8-T9](../../tasks/S8-T9.md), group 4 | being written |
| H06 | Confirmed: a count of −1 passes the cap, a list crashes the model | Name and count typed and bounded in the schema and in `check_plan`; no groups without a cap; the model never raises on a message, and part 8 says a receiver MUST answer `invalid` | [S8-T8](../../tasks/S8-T8.md) ruling 1 | first text pushed, not yet reviewed |
| H07 | Confirmed | One identity for a whole number in filter, hash, group and facet, however it was spelled; said in SPEC-PLAN-17 and SPEC-MERGE-15 | [S8-T8](../../tasks/S8-T8.md) ruling 2 | first text pushed, not yet reviewed |
| H08 | Confirmed, all six kinds of false answer accepted | `check_answer` refuses each; checks that need the plan or the cover live in a second function that gets them; a false child makes its own part `invalid` and leaves its siblings' hits standing | [S8-T8](../../tasks/S8-T8.md) ruling 3 | being written |
| H09 | Confirmed | The promise of equal lists names `beat`. The review's case is added as a vector | [S8-T7](../../tasks/S8-T7.md); [S8-T8](../../tasks/S8-T8.md) ruling 15 | **done** in S8-T7; the vector being written |
| H10 | Confirmed; Medium by the verifier's weight | A1 is judged on the three host builds; the phone-shaped index and its tool come before A2; the cutter comparison gets a tool or leaves A0; the traceability test now refuses a tool whose first user comes before it | [S8-T9](../../tasks/S8-T9.md), group 1 | first text pushed, not yet reviewed |
| H11 | In part | Every line of a pack is checked against the files this asker may see, by a check that shares nothing with retrieval; a rule for cases that have no answer; the rights test runs again when the pack exists; `also_in` never names a copy the asker may not see. *Not accepted:* allowed text beside a hidden line of the same file (labels belong to files) | [S8-T9](../../tasks/S8-T9.md), group 4 | being written |
| H12 | Confirmed | First half: the rule for older generations is replaced by nine rules that run as a model in the repository's checks (`tests/test_vision_retention_model.py`; about 2.5 million sequences, nothing found; the old rules fail in seven ways). Second half: one table for the waiting-list kinds, missing, damaged and unknown form against open, search, listing and update | [S8-T7](../../tasks/S8-T7.md); [S8-T9](../../tasks/S8-T9.md), group 3 | first half **done**; second half being written |
| H13 | Confirmed | The generation-number guard is gone; the guard is length and checksum against the entry, and a derived kind carries the checksums of the files it was made from. The review's planted case joins the store's tests | [S8-T7](../../tasks/S8-T7.md); [S8-T9](../../tasks/S8-T9.md), group 3 | **done** in S8-T7; the planted case being written |
| H14 | Confirmed; due before the network steps | `erased` is answered only when no retained generation and no open handle holds the document; until then "pending", with the reason. Marked open in the design before H3. **For the maintainer:** may an erasure end or wait for running questions | [S8-T8](../../tasks/S8-T8.md) ruling 13; [S8-T9](../../tasks/S8-T9.md), group 9 | being written |
| H15 | Confirmed: 1,001 receivers are refused | The limit is said as a rule now: at most 1,000 receivers to one right, a cover within one message; a wider question is *not designed in this version*. The project's own thousand-instance test is put right. **For the maintainer:** anything larger | [S8-T8](../../tasks/S8-T8.md) ruling 11; [S8-T9](../../tasks/S8-T9.md), group 9 | being written |
| H16 | Confirmed | The model's `merge` refuses parts and covers of unequal number, a partition outside its cover, a partition twice. What a parent cannot verify is said in SPEC-MERGE-08. **For the maintainer, with the network steps:** a list of states for each assigned partition | [S8-T8](../../tasks/S8-T8.md) ruling 4; [S8-T9](../../tasks/S8-T9.md), group 9 | being written |
| H17 | In part; Medium by the verifier's weight | `find` over several indexes is one list after another and is said to be; the test compares sets; the sentence about "all other operations" is corrected from the source. *Not accepted:* that copies in separate indexes change totals | [S8-T9](../../tasks/S8-T9.md), group 7 | being written |

## Medium

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| M01 | Confirmed | A check of each `must` group at the passage; the widths of the plan's fields as limits, each refused by name; "one `b` until D1" said; the local plan and the message's plan told apart | [S8-T9](../../tasks/S8-T9.md), group 2 | being written |
| M02 | Confirmed | The engine's own logarithm becomes an algorithm that was run: written in Python as a test in the repository, constants printed as hexadecimal, its largest error stated; the rule claims no more than was reached | [S8-T9](../../tasks/S8-T9.md), group 2 | being written |
| M03 | In part | Counts are of stored copies; the first open part names analyser and cutter; a test with copies. *Not accepted:* the hash widths differ | [S8-T9](../../tasks/S8-T9.md), group 7 | being written |
| M04 | Confirmed | One stop rule for A1 in all three places; "A1 dropped, it comes with A2" counts as A1 done | [S8-T9](../../tasks/S8-T9.md), group 1 | first text pushed, not yet reviewed |
| M05 | In part | The limit is for one question and a host multiplies it; the default is not a number yet. *Not accepted:* a set gives each index a whole question's budget. **For the maintainer:** the default (VD-85) | [S8-T9](../../tasks/S8-T9.md), group 5 | being written |
| M06 | In part | Each kind of case and Tamil reported apart; a second baseline with neighbours at equal bytes. **For the maintainer:** a gate on one kind | [S8-T9](../../tasks/S8-T9.md), group 4 | being written |
| M07 | In part | The limit of whole numbers holds for the value however written; a whole field is made whole on reading; a number the parser cannot take is `invalid`, not an exception | [S8-T8](../../tasks/S8-T8.md) ruling 5 | being written |
| M08 | Confirmed | Part 8 says the schemas are not the whole check and names the checks beside them; the vectors a schema passes and the specification refuses are listed | [S8-T8](../../tasks/S8-T8.md) ruling 6 | being written |
| M09 | Confirmed | An empty page has no cursor; `direction` and `step` are refused where they mean nothing; one score entry in an order | [S8-T8](../../tasks/S8-T8.md) ruling 7 | being written |
| M10 | Confirmed | The cutter is chosen from the declared kind or the ending of the *name*, before a key is made | [S8-T8](../../tasks/S8-T8.md) ruling 10 | being written |
| M11 | Confirmed | Between the two marks of agreement: mend the rules of judging, draw 40 new cases, once; the persons named alike in both files. **For the maintainer:** moving a mark | [S8-T9](../../tasks/S8-T9.md), group 4 | being written |
| M12 | Confirmed | The phone's rule compares medians, shows smallest and largest, and the table of steps read on a phone agrees with the order of work. **For the maintainer:** the share | [S8-T9](../../tasks/S8-T9.md), group 2 | being written |
| M13 | Confirmed; Low by the verifier's weight | The two slips mended; the comparison of each test's step and layer with its definition joins the traceability test | [S8-T9](../../tasks/S8-T9.md), groups 1 and 8 | partly pushed |
| M14 | Confirmed; Low by the verifier's weight | Two rows, due at H1 | [S8-T9](../../tasks/S8-T9.md), group 8 | being written |
| M15 | In part | At the limit, one over, and two questions at once; the counter of opened lists at A2. *Not accepted:* that a plan's limits are first tried at H1 | [S8-T9](../../tasks/S8-T9.md), groups 2 and 5 | being written |
| M16 | Confirmed | After a restart without contact the age is unknown and passes no `max_age`. **For the maintainer:** the form of "unknown" | [S8-T8](../../tasks/S8-T8.md) ruling 12; [S8-T9](../../tasks/S8-T9.md), group 9 | being written |
| M17 | Confirmed | The warning about a synced folder stands in the report of a write too; the case is a row in the failure register and an open question. **For the maintainer:** whether such a write is refused | [S8-T7](../../tasks/S8-T7.md); [S8-T9](../../tasks/S8-T9.md), group 3 | the row **done**; the rest being written |
| M18 | Confirmed | The texts follow the source: the mode `vector` on an index without vectors answers nothing, only `hybrid` falls back to words. **For the maintainer:** the refusal of VD-81, widened to the mode | [S8-T8](../../tasks/S8-T8.md) ruling 14; [S8-T9](../../tasks/S8-T9.md), group 3 | being written |
| M19 | Confirmed | A set stays in the isolate that made it; "as today" goes | [S8-T9](../../tasks/S8-T9.md), group 7 | being written |

## Low

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| L01 | Confirmed | "for new kinds" | [S8-T9](../../tasks/S8-T9.md), group 1 | first text pushed, not yet reviewed |
| L02 | Confirmed | `truncated`: not every file was indexed in full | [S8-T8](../../tasks/S8-T8.md) ruling 14; [S8-T9](../../tasks/S8-T9.md), group 8 | being written |
| L03 | Confirmed | Cosine: three running sums, with a second way in `f64` | [S8-T8](../../tasks/S8-T8.md) ruling 14; [S8-T9](../../tasks/S8-T9.md), group 8 | being written |
| L04 | Confirmed | "inside one index" | [S8-T9](../../tasks/S8-T9.md), group 7 | being written |
| L05 | Could not be checked (an outside source, no network) | The sentence in `research.md` is narrowed to what the review says the source allows, and says the source was not opened by us | [S8-T9](../../tasks/S8-T9.md), group 8 | being written |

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

The pattern it found is right: the table by rule promises what a test's own definition does not say. For every row it or the verifier calls Partial or No, the promise moves into the test's definition, or is struck ([S8-T9](../../tasks/S8-T9.md), ruling 10). State: being written.

## What the verification found beyond the review

| Found | What is done | Where |
| --- | --- | --- |
| A cursor can be larger than a message (3.0 MB with 1,000 long keys) | SPEC-MERGE-17 bounds its bytes; a list whose next cursor would be longer ends there and says why | [S8-T8](../../tasks/S8-T8.md) ruling 8 |
| A table that is always in use is never freed by a trim | Said in the design; the memory test measures after the threads have stopped | [S8-T9](../../tasks/S8-T9.md), group 5 |
| The project's own thousand-instance test leaves no room in the right for one merger | The test is put right | S8-T9, group 9 |
| The model contradicts itself on 1 and 1.0 (one filter value and hash, two groups) | With H07 | S8-T8 ruling 2 |
| The design's "last bit or two" is too small from five words on | With H01 | S8-T9, group 2 |
| Today's `find` cursor accepts another question; `scan`'s refuses it | A small task for today's engine, apart from the vision; not yet filed | |

## For the maintainer

None of these is taken. Each is a row in [the decisions](../decisions.md) with a recommendation, what was refused and what "no" costs.

- **Before A2:** whether a change of order by rounding is accepted once (H01); the phone's share (M12).
- **Before B1:** the refusal of vector questions an index cannot answer, widened to the mode (M18, VD-81); whether a write into a folder named as synced is refused (M17).
- **Before B3:** the default limit of memory (M05, VD-85).
- **Before C0 is frozen:** its marks of agreement and a gate for each kind (M11, M06).
- **With the network steps:** erasure against kept generations and open handles (H14); questions wider than 1,000 receivers (H15); a list of states for each assigned partition (H16); the form of an unknown age (M16).
- **The review's own six questions** are put to him as it wrote them; none is answered yet.

## What a second reading should look at

1. The rows marked done, against the commit named in each task's Report.
2. The nine statements above, if the reviewer still holds them.
3. H01's new measure and its proof, and M02's algorithm, which the authors could check only against themselves.
4. The retention model: it knows nothing of two writers, of a file system that keeps a later rename and loses an earlier one, or of Windows.
5. Anything this answer calls corrected that is not.

## Not done here

No engine code was changed by any of this; these are documents, a reference model, schemas, vectors and the checks that hold them together. The pull request of the review is not merged: one link at its line 414 trips the repository's check for private paths (a folder named `home` followed by a short name in a web address), and by governance only its author changes it; writing that folder's first letter as `%68` passes.
