**MERGE WITH FOLLOW-UPS.** One before the merge: the web address on the review's line 414, which makes the repository's checks fail.

# Pull request 33 verified: the outside peer review of the vision, finding by finding (23 Dec 2026)

**Who.** Claude Opus 5.6 (`claude-opus-5-6`). The authors of the reviewed specification, design and test plan are the same model. So my agreement with those texts counts for little, and so does my opinion of them. What counts below is what was run, and the line that was opened.

**What.** Pull request 33 adds one file, the peer review (`docs/vision/reviews/2026-12-23-peer-review-openai.md` on the pull request's branch; not on `main` while the pull request is open, so no link here), by a model of another vendor. It read `9e3f2e55`. I checked it on `e792293d`, which is the final `task/S8-T6` (`d7acd2ea`) with the review joined; the two differ only in the Report of a task file. "S8-T7" is the corrections task running beside this one; its rulings and its branch at `48fca11d` were read.

**Run** (Python 3.9.6, no Zig, no device, no network):

- `python3 -m unittest tests.test_vision_spec_vectors tests.test_vision_traceability`: 41 tests, OK.
- The review's scripts for H01 and H16: the same output as printed there, to the last bit.
- Own scripts in `SCRATCH/pr33/`: `probes.py` (H04, H06 to H09, H15, M07 to M09), `last.py` (H03, H12, H15, M12), `more.py` (cursor size, numbers), `trace.py` (M13), and for H01 `reorder.c`, `worst.py`, `ordinary.c`.

**Read:** the review; the specification with model, schemas and the vectors concerned; the design; the test plan; registers and decisions; the three other readings; the Zig and Dart source named below.

## The result in short

| Weight given by the review | Confirmed | In part | Not confirmed | Could not check |
| --- | ---: | ---: | ---: | ---: |
| High (17) | 14 | 3 | 0 | 0 |
| Medium (19) | 14 | 5 | 0 | 0 |
| Low (5) | 4 | 0 | 0 | 1 |

- **Every finding that can be run was reproduced.** No finding fell as a whole. Nine single statements inside findings did not hold; they are [listed](#statements-inside-the-findings-that-did-not-hold).
- **All hold against the text at `e792293d`**, none only against an older one. S8-T7 has since closed H09, H13 and the first half of H12, and touched M17.
- **Its verdict, "not fit to cut build tasks", is right for most steps and too wide as a sentence.** A0, D0, H0 and the open half of C0 can start now, A1 after two corrected sentences. The review's own table says nearly the same.
- **I would lower four weights:** H10 and H17 to Medium, M13 and M14 to Low. H14 and H15 are High for the network steps and hold up no step from A0 to E2.

## The High findings

"Maintainer" says whether the *smallest* mend needs his word, because it touches a format, a contract, a capability, a quality bar or a principle.

| Id | Result | Weight | S8-T7 covers | Smallest mend | Maintainer |
| --- | --- | --- | --- | --- | --- |
| H01 | Confirmed, and it can be worse | High | No | Replace the fixed 4 units ([below](#h01-in-full)) | **Yes**, for which changes of order are accepted |
| H02 | In part | High | No | Under a filter by path, prefix or time: `not_text` is `null` and `complete` is false, unless the root's count is 0 | No. Storing one entry a file instead: yes |
| H03 | Confirmed | High | No | `take` as the prose has it; one counter of kept bytes | No |
| H04 | Confirmed | High | No | Ordinary JSON in the cursor text; `top_k` fixed over pages; labels in the member `local` | No |
| H05 | Confirmed | High | No | Six rules, and a small case for each | No |
| H06 | Confirmed | High | No | Type and range in the schema, cap in `check_plan` | No |
| H07 | Confirmed | High | No | One spelling of a whole number as group and facet name | No |
| H08 | Confirmed | High | No | Seven checks in `check_answer` | No |
| H09 | Confirmed | High | **Wholly** | Done there: the promise names `beat` | No |
| H10 | Confirmed | Medium | No | Four cells in the tables of tools and steps | No |
| H11 | In part | High | No | A rights check in VT-EVID-04; a rule for cases without an answer | No |
| H12 | Confirmed | High | First half wholly, second not | Say what a missing waiting file does to the open | No, but it goes with VD-51 |
| H13 | Confirmed | High | **Wholly**, by the branch's text | Done there; one planted case is owed | No |
| H14 | Confirmed | High, for H3 | No | `erased` only when no kept generation and no open handle holds the document | **Yes** |
| H15 | Confirmed | High, for H1 on | No | Say now: at most 1,000 receivers to one right; larger is not designed | **Yes**, for anything larger |
| H16 | Confirmed | High, for H1 on | No | Length check in `merge` now; a list of states for each partition later | The list: **yes** |
| H17 | In part | Medium | No | Say that `find` over several indexes is one list after another, not one order | No. One common order: yes |

### H01 in full

**(a) Does the design move the groups in the sum? Yes.** Today `engine.zig` `queryTraced` takes tokens that got a group out of the plain words, and `fuzzy.zig` `scorerTerms` puts the plain words first and the groups after them. `postings.zig` `SparseScorer` adds in that order. The design adds in the question's order (`plan-and-scoring.md`, step 4 of the loop, and its own table "What changes once"). Only `content` moves by this; `both` adds in the question's order today. Two more causes fall under the same bar: title words (byte order today, `title_field.zig` `scoreQuery`) and the engine's own logarithm.

**(b) Can the inputs occur? Yes, in a folder nobody has shown us.**

- A group's document frequency is the largest of its members' (`fuzzy.zig` `Group.bodyFrequency`), so it can be near the whole collection. The formula then gives a small positive weight, with no floor and no list of words left out.
- I found no limit on the number of words or groups in a question. The planned format allows 64 groups.
- A passage of 1,600 characters can hold 34 such words and a rare one.
- It needs a collection where every passage carries the same 34 words (forms, templates), each of them grouped, and a question that repeats them all. As a household's question it is not to be expected.

**(c) How large can it be?** Counted in units in the last place of the larger score.

*Bound, proved.* All parts are 0 or more. The first addition, to 0, is exact, so `n` parts have `n − 1` rounded additions. Each errs by at most half a unit of the partial sum, which is never above the final one. So one order is at most `(n − 1)/2` units from the true sum, two orders of one passage differ by at most `n − 1`, and when two passages change places, the old gap and the new gap **together are at most `2(n − 1)`**. For 35 parts that is 68; the review found 23. "Within 4 units" is certain only for **three** parts. (In steps between neighbouring numbers a distance can count double where it crosses a power of two.)

*Search with words that stand in nearly every passage* (`worst.py`, scoring by the reference model):

| Parts | Old gap + new gap found | Bound | A gap over 4 found |
| ---: | ---: | ---: | --- |
| 4 | 2 | 6 | no |
| 6 | 4 | 10 | no |
| **7** | 6 | 12 | **yes** |
| 8 | 6 | 14 | yes |
| 12 | 10 | 22 | yes |
| 20 | 18 | 38 | yes |
| **35** | **33** (1 and 32) | 68 | yes |
| 64 | 62 (59 and 3) | 126 | yes |

So the review's 23 is not the worst: 33 at the same length.

*Search with ordinary words* (`ordinary.c`: 1,000 to 100,000 passages; words in at most 60 % of them; half of them grouped; for each question every passage with counts 0 to 4 and three lengths, hundreds of thousands of possible passages):

| Words | Questions | One score moves by up to | Questions where some possible pair changes places | With a gap over 4 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 4,000 | 2 | 62 | 0 |
| 5 | 4,000 | 3 | 855 | 0 |
| 7 | 600 | 4 | 572 | 0 |
| **8** | 120 | 4 | 116 | **2** (old gap 5) |

These are passages that *could* exist. Of 160 million random pairs with 3 to 10 words (`reorder.c`), 3 changed places, none by more than 2 units in all. So a run on the project's four question sets would probably meet the bar. **The bar is still wrong:** it is a *stop* rule, a right build with a question of seven or more words can break it, and the design's "last bit or two" is too small from five words on. A bar loosened after the run is what rule 2 of the test plan forbids. I ran nothing on the title part and the logarithm; both can only add.

**(d) What A2's measure should say.** A proposal:

> The test build takes the causes one at a time: groups in place, title order, logarithm, tie inside a file. Every pair that changes places is listed with its cause, its two gaps and the number of parts. For "groups in place" the old gap is at most `2(n − 1)` units of the larger score, with `n` the parts of the longer sum; one more is a fault in the loop. The other causes get an allowance worked out the same way before the first run. How many pairs move, and whether one moves into or out of the first ten, is reported for each question set. *Stop:* a pair no cause explains, or a judged question worse.

The same sentence stands in `order.md` A2, `by-step.md` A2, VT-PLAN-04 and VT-PLAN-08, and proof 2 of `plan-and-scoring.md`; all five move together. VT-PLAN-03 should draw up to 64 groups and not 8. **For the maintainer:** is a change of order by rounding accepted once, however long the question (my reading of VD-03)? The other way, the old order of adding kept as a second rule, is named and refused in the design.

### The others, with what was run or read

**H02, in part.** `evidence.md`, table "What the index stores of files it did not search": `not_read` is "for each root the counts by kind, never a name", and the filter has `paths`, `path_prefix`, `modified_from` and `modified_to`. Two folders with one picture each, under `alpha/` and under `beta/`, store the same thing, and the prefix `alpha/` needs two answers. VT-EVID-01 would find it only if its folders were asked with a filter. *Not a case today:* a visible root with a file of stricter labels in this count. The walk that counts `not_text` knows only the root's labels; labels for one file come from a host by `apply_changes`, which never reports such a file. *Half open:* old text of a file that is now unreadable. The design counts the file in its state, but no passage says that it is old.

**H03, confirmed by carrying out the pseudocode** (`last.py`). A takes table T1; `drop`; B takes: `value` is there but `dropped`, so T2 is made and `pins` is set to 1. A gives back: `pins` is 0 and `dropped` is set, so **T2 is freed while B reads it, and T1 is never freed**. The prose five lines below has it right: B takes the dropped value and `dropped` is cleared. The second half holds too: each table has its own lock and all share one `kept_bytes`; two made at once can both find room. *Mend:* correct `take`; reserve the bytes in one atomic counter before making, give them back on failure; one test with fixed steps (A, trim, B, give, give) beside VT-MEM-02.

**H04, confirmed.** `model.canonical({"place":[1.25],"groups":[["x",1]]})` gives `{"groups":[["x",3ff0000000000000]],"place":[3ff4000000000000]}`, and `json.loads` refuses it. SPEC-MSG-07 says itself that this form is only hashed. `several-indexes.md` "Pages" puts it into the cursor. `top_k` "may differ from page to page", but `k` is in the plan and so in its id: the vector's plan with `k` 51 for 50 and the old cursor is refused, "the cursor belongs to another plan". Labels are in neither the plan id nor `local`.

**H05, confirmed by reading** the nine steps of `evidence.md`. `max_passages` stands in the table of inputs and in no step. A pick that touches *two* chosen pieces is not described. When the first pick is too large, "the lines around the best line are kept", but a line has no largest size and `max_bytes` may be 256. Not said: whether the line ends between joined lines count, how a tie between questions is broken, when the 16 tries begin again, and which lines and root `also_in` means (it lists paths). *Mend:* a rule for each; for the line that is too long, "no text, `left_out` counts it" is the smallest.

**H06, confirmed.** With the plan of V-PLAN-045 (a cap of 1), `check_plan` accepts `["v1","bad"]`, `["v1",-1]`, `["v1",true]`, `["x",101]`, and also `["v1",0]` and `["v1",1.5]`. `[["list"],1]` ends in a `TypeError`. In `first_k` a count of −1 lets **two** hits of a group through a cap of 1, and `"bad"` crashes it. *Mend:* in `search.schema.json` a name of text and a whole number from 1; in `check_plan`, no number above the cap's `most`, no list of groups without a cap; six vectors.

**H07, confirmed.** Points 1 and 1.0 in two documents: two groups under a cap of 1, and the facet rows `['1',1,1]` and `['1.0',1,1]`. 0 and −0.0 part in the same way. In the same model the filter "is 1" passes 1.0 and the hash of both documents is equal, so it contradicts itself. *Mend:* in `group_of` and `_leaf_facet`, write a whole number as decimal digits without a point; one sentence in SPEC-PLAN-17 and SPEC-MERGE-15; two vectors.

**H08, confirmed, all of it.** From V-MSG-006, each accepted by `check_message`: the list of words twice; `documents_known` 0 with `documents_covered` 100; one missing row twice with fitting sums; `missing_bound` 0 beside a named bound of 11.0; the hits in reverse; the first partition in its own `also_at`. A wrong sum is refused, so the check does run. With the false bound `could_missing_change` says `no`; with the honest one, `yes`. *Mend:* these checks, those that need the plan in a second function that gets it, and a vector for each.

**H09, confirmed and closed.** One plan, one partition, `beat` 1.0 against none: 0 hits and 1 hit, equal coverage and digest, no reason given. S8-T7 has "to questions with the same `beat`" in SPEC-ANSWER-13.

**H10, confirmed, Medium.** VT-KERN-01 (A1) asks for "all five builds of VT-BITS-01", two of them phones, and A1 says "Phone again: No". `to-build.md` gives TB-08 "first needed by B1", while `data.md` gives its product D-PHONE to "A2, B1", and VT-PHONE-01 at A2 uses it. VT-CUT-02 at A0 needs a third cutter and a harness that no row of `to-build.md` names. It costs a builder a day, not a user an answer. *Mend:* A1 on the three host builds; TB-08 at A2; a row for the cutter harness, or VT-CUT-02 out of A0; "A1 dropped" counts as A1 done.

**H11, in part.** Confirmed: VT-EVID-04 checks bytes, lines, repeats and beginnings, and no rights, while `by-failure.md` F-91 claims "every line of a pack belongs to files the asker may see" for it. VT-QUAL-05 wants "every answer" on named lines, while a tenth of the cases have none. VT-QUAL-07 gives no rule for "passed off as an answer". *Not a case:* allowed text beside a hidden **line**: labels belong to files, and pieces join only inside one file. Part of the gap is also closed by VT-RIGHTS-02, "all operations", if it is run again when the pack exists; no row says so. What is left as a real leak is `also_in`, which could name a hidden copy.

**H12, confirmed.** First half: with the old rule carried out as written, no file of generation 17 stays after the first new publish at `keep_generations: 2` (`last.py`). The third reading found the same by its model, and S8-T7 replaces the rule. Second half: `store.md` gives kinds 8 and 9 the class `required`, whose file is checked at open, and then says a missing one "must refuse the *listing* and not the open". That sentence still stands on the S8-T7 branch. *Mend:* one table: missing, damaged, unknown form, against open, search, listing, update.

**H13, confirmed.** `source.zig` `parseHeader` has no generation, nor do the headers of documents and lexical, so nothing could be compared. S8-T7 now compares length and checksum with the entry, and gives a new `derived` kind the checksums of the files it was made from. That is the review's mend. *Owed:* the review's planted case, an old derived file **with** its matching old entry, in VT-STORE-06.

**H14, confirmed by reading.** `instance-among-others.md` "Copies and their age": the copy merges the segment "and only then answers `erased`". Neither the older generation that `keep_generations` holds nor an open handle appears there, and `store.md` keeps both alive on purpose. SPEC-RIGHTS-14 demands removal "from what it stores". VT-NET-13 looks "in every file after `erased`" and would find the kept generation, but not the handle. It is due before H3, not now. The maintainer's part: may an erasure end or wait for running questions?

**H15, confirmed.** 1,000 receivers in `rights.for` pass the schema, 1,001 do not. The review's three sizes are right (6,891, 888,891 and 9,888,891 bytes). With names of 16 characters, 60,000 partitions already make 1,140,001 bytes, over the limit of a message. *Two things make it sharper:* the project's own VT-NET-16 asks 1,000 instances "in trees", which leaves no room in the right for one merger beside them; and `distributed-search.md` section 2 promises "several thousand" managed devices.

**H16, confirmed.** Its script gives `1 1 1`, `2 1 2`, `1 2 1` and no refusal. Two faults in one: `merge` pairs parts and covers with `zip`, which drops the rest without a word (a fault of the model, two lines); and a part counted as `skipped` or `answered` without a hit is never named, so SPEC-MERGE-08's MUST cannot be carried out for it (a gap in the message). Inside one process (E1, E2) the set gives each part its name, so only the first matters there.

**H17, in part, Medium.** `find.zig` `rankedBefore` sorts by score first and by path after, so the opening sentence of `today-and-later.md` ("all others order by path or name one file") is wrong, and lists put one after another are not one index's order. The cursor holds the generation and a place, not the question. *Not confirmed:* that copies in several indexes change the totals. `Context.deduplicate` compares only passages with equal path that overlap in lines, and the path carries the root; which passages match does not depend on statistics either. So VT-SET-12, which asks for "the same places and the same totals", can pass, except where a word ending in `*` meets the limit of 1,000 words in one large index and not in seven small ones. *Mend:* the sentence, and in VT-SET-12 "as sets".

## The Medium and Low findings

| Id | Result, and what shows it | Weight | S8-T7 covers | Smallest mend | Maintainer |
| --- | --- | --- | --- | --- | --- |
| M01 | **Confirmed.** `plan-and-scoring.md` says "none beyond `u32` counts" over fields of `u16`; one `b` for all fields; step 1 of the loop asks for a `must` group in the whole index, no step asks it of the passage (SPEC-PLAN-08) | Medium | No | A check of `must` at step 4; field widths as limits, each refused by name; "one `b` until D1" said | No |
| M02 | **Confirmed.** "A fixed series of additions, multiplications and divisions" names no series; VT-BITS-02 lets exceptions pass if they are "counted and equal" | Medium, blocks A2 | No | Print the constants as hexadecimal, the number of terms, the range; a largest error in units | No |
| M03 | **In part.** Copies in two indexes count twice in the sum (`several-indexes.md`, "One plan"), and VT-SET-01 cuts by file, so it never has any. No rule says whose analyser is the right one when the parts differ. *Not so:* the hash widths. 16 bytes are the 32 digits of SPEC-DATA-08, and the short group hash is compared by its text already | Medium | No | One sentence: counts are of stored copies; the first *open* part in the set's order names analyser and cutter; one test with copies | No |
| M04 | **Confirmed.** Stop on "no gain" (`order.md`), on "under 5 % *and* another class slower" (`plan-and-scoring.md`), on under 5 % (`by-step.md`) | Medium | No | `by-step.md`'s form in all three; "dropped, comes with A2" counts as done | No |
| M05 | **In part.** Nothing bounds several handles or several questions together, and the default is "8 MiB + tables". *Not so for a set:* there one bounded allocator serves the whole question, and shares do not move | Medium | No | Say it is a limit for one question, and that the host multiplies; the default with VD-85 | **Yes**, VD-85 |
| M06 | **In part, mostly judgement.** True: the kinds of case are laid out by task, Tamil is no kind of its own, and one share over all kinds can hide the loss of one. But lost cases are listed by id and precision is reported | Medium | No | Report each kind and Tamil apart; run ten passages *with their neighbours* as a second baseline | A new gate: **yes** |
| M07 | **In part.** 9007199254740992 is refused, `9007199254740992.0` and `9.007199254740992e15` pass; `passage` 0.0 passes `check_message` and crashes `serve_fetch` with a `TypeError`. The 5,000-digit number was *refused* here, since Python 3.9 has no limit on digits; by reading, `read_json` does not catch the `ValueError` that newer versions raise, and the repository's checks run on 3.11 | Medium | No | The limit on any number without a fraction; make such a number whole on reading; catch `ValueError` | No |
| M08 | **Confirmed.** V-MSG-001 with `k1` 1.2: the repository's own schema check says nothing, the model refuses | Medium | No | One sentence in part 8: a schema alone is not enough, `title: binary32` is a rule; name the vectors that show it | No |
| M09 | **Confirmed.** `next_plan` on an empty page: `IndexError`. `{"by":"score","direction":…}` is accepted both ways, does nothing, and adds a second score entry and another plan id | Medium | No | Refuse `direction` and `step` where they mean nothing; "an empty page has no cursor" | No |
| M10 | **Confirmed.** SPEC-PASS-02 cuts by the ending of the *key*, SPEC-DATA-05 advises a hash as key, and a hash has no ending | Medium | No | "by the ending of its name, before the key is made" | No |
| M11 | **Confirmed.** Pass at 95 %, stop under 85 %, nothing for 85 to 94. `by-step.md`: the builder "writes folder and cases"; `data.md`: two writers, "neither builds C1 or C2" | Medium, blocks C0's freeze | No | Between the two: mend the rules, draw 40 new cases, once. `data.md`'s persons in `by-step.md` | Moving a bar: **yes** |
| M12 | **Confirmed.** Old times nine of 10 and one of 100, new all 99: passes, since only the old *largest* counts. `order.md` asks the four figures of every step, the phone table frees twelve | Medium, before A2 | No | New median not above old median by more than a share fixed before; both smallest and largest shown | The share: **yes** |
| M13 | **Confirmed,** without a present fault from it: `trace.py` compared step and layer of every row of `by-rule` and `by-failure` with the definitions and found no difference in 138 tests. Real and small: VT-LIST-02 says "C4" and "E1" for one thing; `not-testable-yet.md` says 15 of 170 for 176 | Low | No | Mend the two; those 20 lines could join the test | No |
| M14 | **Confirmed.** SPEC-SCOPE-05 is a MUST and called "no duty". SPEC-MSG-20 can be broken on purpose by a test of the host | Low | No | Two rows, due at H1 | No |
| M15 | **In part.** True: VT-MEM-03 tries one byte under and never exactly at the limit; nothing cancels a question or runs several under one sum. *Not so:* that limits are first tried at H1. V-PLAN-020 (65 groups) and V-PLAN-067 (1,001 groups) run at A2 in VT-PLAN-01 | Medium | No | "At the limit" and two questions at once in VT-MEM-03; the counter of opened lists at A2 | No |
| M16 | **Confirmed.** SPEC-RIGHTS-11 measures the age by the copy's "own stopwatch"; no text says what it reads after a restart | Medium, before H3 | No | After a restart without contact the age is unknown and passes no `max_age`. Needs a way to say "unknown" | **Yes**, a field's form |
| M17 | **Confirmed.** The warning stands in `ss_status`; a host that updates first never sees it | Medium | Partly: a row and an open question | The warning in the report of a write too | Refusing the write: **yes** |
| M18 | **Confirmed.** See claim 1. The rule of VD-81 speaks of "asked *with a vector*"; the mode `vector` without one stays silent and empty | Medium, before B1 | No | Split the row in the conformance table; VD-81's rule for the mode, with or without a vector | With VD-81: **yes** |
| M19 | **Confirmed.** See claim 29 | Medium, before E2 | No | Strike "as today"; keep the set in the isolate that made it | No |
| L01 | **Confirmed.** `design/README.md` line 43: "a one-way step, the only one planned", against S8-T6's ruling 1 | Low | No | "for new kinds". A0's four files are right; they are others than the four of later steps | No |
| L02 | **Confirmed.** See claim 15 | Low | No | "not every file was indexed in full" | No |
| L03 | **Confirmed.** See claim 13 | Low, before C4 | No | "three running sums, with a second way in `f64`" | No |
| L04 | **Confirmed** as a missing word, and the review says itself that it saw no collision | Low | No | "inside one index" | No |
| L05 | **Could not check:** the source is outside and I had no network. The sentence stands in `research.md` as quoted | Low | No | If the source says it: strike "spelling variants" from what goes "further" | No |

### Statements inside the findings that did not hold

1. H02: a file with stricter labels inside a visible root's `not_text` count. Not reachable today.
2. H11: allowed text beside a hidden line of the same file. Labels belong to files.
3. H17 and claim 26: copies in separate indexes change totals or what is joined.
4. M03: the hash of 16 bytes differs from the specification's.
5. M05: a set lets each of its indexes use a whole question's budget.
6. M07: the crash on 5,000 digits, not reproduced on Python 3.9.6 (probably true on 3.11).
7. M15: limits of a plan are first tried at H1.
8. Audit row PLAN-21: no test of a cursor with a group twice, a null score or a vector. V-PLAN-046 to 048 and 063 to 066 are these and run at A2.
9. Audit row DATA-18: VT-PLAN-08 compares `both` with today's engine, which counts names in files; a wrong count would show.

## Today's engine: the claims

**The six it calls wrong**

| # | Mine | Where, and what it does |
| ---: | --- | --- |
| 1 | **Wrong,** for the mode `vector` | `hybrid.zig` `searchSparseTraced`: words are searched if the mode is not `vector`, vectors only with a vector. `ops.queryVector` drops the vector and keeps the mode. So the answer is empty; only `hybrid` falls back to words. The second reading and S8-T6 took over the wrong claim |
| 13 | **Incomplete** more than wrong | `scoring.zig` `cosineSimilarity`: three sums in `f32`, two roots, a division; `cosineWide` in `f64` if it overflows. "One running sum" can be read as "not eight lanes" |
| 15 | **Wrong** | `service.zig` `completenessOf`: `truncated` means that a visible file was given and not indexed in full |
| 26 | **Wrong** as to order | `find.zig` `rankedBefore`: score, then root, path, line. Its half about copies does not hold (above) |
| 29 | **Wrong** | `search_simpli_base.dart`, class comment: "FFI handles cannot cross an isolate boundary"; `_handle` is private |
| 30 | **Wrong only without its condition** | `chunker.zig` `chunkId`: SHA-256 of path, lines and text, the first 10 bytes. By chance alone two are not to be expected |

**Twelve of those it calls right:** all twelve are right.

| # | Where |
| ---: | --- |
| 2 | `ops.zig` `parseSearch`, the list of allowed fields |
| 8 | `hybrid.zig` `matchesPath`: `startsWith` on bytes |
| 9 | `engine.zig` `queryTraced`: collection from roots and labels; the prefix acts in `hybrid.inScope` |
| 10 | `scoring.zig` `bm25Contribution`: `@log` inside |
| 11 | `fuzzy.zig` `scorerTerms` |
| 12 | `title_field.zig` `scoreQuery` sorts words by bytes; `Titled.better` takes the smaller id |
| 14 | `fuzzy.zig` `weightOf` |
| 19 | `find.zig` `parseCursor`: generation and place only. `scan.zig` `parseCursor` *does* bind a hash of the request with its roots and labels: a pattern for `find` lies next door |
| 22 | `ops.zig` `evidence`, `service.zig` `readSpan`: the scope is tested again for each |
| 24 | `lifecycle.zig` `tryAcquireWriter`; `generation_alloc.zig` |
| 31 | `lifecycle.zig` `pruneSupersededWithSource`: both files, `min(keep − 1, complete)` |
| 32 | `generation_alloc.zig` `decodableManifestGeneration` makes a `MANIFEST` it cannot decode 0; `currentGeneration` passes the error on |

## Can the first steps be cut?

"Now" is this text with S8-T7 merged. Each step still waits for the decisions `order.md` names.

| Step | The review | Mine, now | Yes after |
| --- | --- | --- | --- |
| **A0** | Conditional yes | **Yes** | Nothing. Take VT-CUT-02 out or give it a tool (H10); it does not touch the move of the files |
| **A1** | Conditional yes | **No, by two sentences** | M04 and H10 |
| **A2** | No | **No** | H01, M01, M02, M12; TB-08 moved up (H10) |
| **A3** | Yes for one list | **Yes for one list,** once A2 is in. It joins the engine's own list, so no message is read | A2; VT-LIST-02's wording |
| **B1** | No | **No** | S8-T7; H12 second half; M18 with VD-81; M17 |
| **B2** | No until B1 | **No until B1** | B1; nothing of its own from the review |
| **B3** | No | **No** | H03, M05, "at the limit" of M15 |
| **C0** | Open half yes | **The same** | Freeze: M11, the negative cases of H11, VD-84 |
| **C1** | No | **No** | H02 |
| **C2** | No | **No** | H05, H11, C0 frozen, C1 |
| **C3** | No until C2 | **No until C2** | VT-QUAL-07's rule (H11) |
| **C4** | not in its table | **No** | M18, L03, VD-58 |
| **D0** | not in its table | **Yes** | Nothing |
| **D1** | not in its table | **No,** as `order.md` says itself | VQ-113, VQ-119; M10 |
| **D2, D3, D5** | not in its table | **No** | D1; H07; M09 for D2 |
| **D4, D6, D7** | not in its table | No finding of the review stands against them; `order.md`'s own open points do | D7: say whether the 100 are before or after the half is held out |
| **E1** | No | **No** | M03, H07; the length check of H16 |
| **E2** | No | **No** | H04, H06, H17, M19, M05 |

## Its audits, a sample of twenty rows

| Row | Criticism | One case that closes it |
| --- | --- | --- |
| SCOPE-01 | Right: flight mode stands in `by-rule`, not in VT-PHONE-01 | The four figures with the network off, and one update |
| SCOPE-05 | Right | One refused message of each kind: code there, reason empty, still valid |
| DATA-01 | Right: VT-VALUE-02 tries values, no broken declaration | A declaration with an unknown member, and one without its version |
| DATA-03 | Right: VT-SEG-02 shows the segment, not the collection | Documents of two collections into one partition: refused |
| DATA-04 | Right: a key twice stands in `by-rule` only | One key twice in one index: refused |
| DATA-18 | Weak (above) | None needed |
| PLAN-07 | Right: the MUST is about giving less, the test about the range | `k` 1,000 at an instance whose limit is 100: `too_expensive` |
| PLAN-18 | Half right: V-PLAN-043 refuses `show` above `k`; that the leaf does not read `at_asker` is not in VT-VALUE-08 | One plan with and without it: equal lists from the leaf |
| PLAN-21 | Wrong but for H06 (above) | H06's six vectors |
| PLAN-22 | Half right: two limits run at A2, not "before any work" | Each limit and one more, counter of opened lists 0 |
| ANSWER-08 | Right: ten copies stand in `by-rule` only | One document in ten partitions, arriving in reverse |
| ANSWER-16 | Right: `none` said always gives equal bytes | Three askers of V-ASK-002 to 004 through the engine, the word itself compared |
| RIGHTS-18 | Right: nothing tries to publish | A document with a label outside the list: refused at the write |
| MSG-14 | Right: the log of times stands in `by-rule` only | A tree of three levels: each child's `time_ms` below its parent's |
| MSG-20 | Right | A host test without encryption: no byte of the question is sent |
| HW-01 | Half right: the digest leaves out order, but VT-SET-01 compares whole answers on two processors from E1 on | At A2 a digest of whole answers beside that of scores |
| F-32 | Right: "every byte but `generation`" does not name the digest and the sequence | The three exceptions named in the test |
| F-64 | Half right: sync cannot be tested, late files can | A folder with one file of the present generation missing: open refuses, nothing is removed |
| F-86 | Right to ask for an open handle over a prune | An open handle on the older generation, `keep_generations` 1, answers on after it |
| F-91 | Right (H11) | Every pack line against the list of files this asker may see |

Of the twenty, thirteen are right, five are half right (PLAN-18, PLAN-22, HW-01, F-64, and PLAN-21 but for H06), one is weak, and F-86 asks for more than a "yes" row needs. The pattern is one: **`by-rule.md` promises what the test's own definition does not say.** Moving those words into `by-step.md` closes five of these rows (SCOPE-01, DATA-04, PLAN-18, ANSWER-08, MSG-14).

## The review as a file of this repository

- **The home-path check fails for one reason only:** line 414, a link whose path has a folder named `home` followed by a person's short name. `scripts/check_no_home_paths.py` names no other line. No user's path is in the file.
- **Which jobs:** in `checks.yml` the checker runs through `tests/test_privacy.py`, inside the whole Python run, in the jobs `checks`, `native-linux` and `native-linux-release`. I ran that test: it fails with this line alone. `unicode-13-goldens` does not run it, and `native-package.yml` is not started by a change under `docs/`. I did not see GitHub's own pages; that its failures are these is by reading. Steps after the failing one do not run, so they are unproven.
- **Mend:** write the `h` of that folder as `%68`, exactly as `research.md` line 150 already does for the same paper. Governance says that nobody edits a review afterwards; before the merge this is the moment, with one line in the pull request.
- **Else clean:** no personal data, no held-out question, answer or outcome; no space at a line's end; one newline at the end. Its own figures are marked as arithmetic or as run, and those I ran again agree.
- **Form of a whole reading** (governance, section 5): verdict, numbered findings with evidence and mend, sources opened, what was not checked. All there. It names its vendor and says openly that it does not know its exact model; four helpers did parts of it. Its external table was not checked here (no network).
- **Where to merge:** the pull request is one file on `main`. The specification, design and test plan it speaks of are not on `main` yet. It should go in with them or after them, or a reader finds a review of nothing.
- **After it:** the author owes an answer to each of the 41 numbers.

## What all four readings missed

1. **A cursor can be larger than a message.** SPEC-MERGE-17 counts groups, not bytes. 1,000 documents with Tamil keys of 1,004 characters give a next page of 3,016,638 bytes; `check_plan` accepts it and `read_json` refuses it. With plain letters it is 1,014,638, just under. E2's design has the right rule ("a cursor that would be longer ends the list"); the specification needs it.
2. **`ss_trim` may never free a table that is always in use.** By the prose of H03 every new question clears `dropped`. With questions that overlap without a gap the mark never lasts until `pins` is 0. VT-MEM-02 asks for "after level 2 within 1 MiB of the base" beside eight threads that ask: it must say *after the threads have stopped*, or the rule must change.
3. **The project's own test breaks the limit of H15:** VT-NET-16, 1,000 instances in trees, fills the right to its last name; one merger beside them is refused.
4. **The model contradicts itself in H07:** one filter value and one document hash, but two groups.
5. **The design's "last bit or two"** for the move of grouped words is too small from five words on (H01).
6. **`find`'s cursor** passes another question unnoticed today, while `scan`'s refuses it. A small task for the engine of today, apart from the vision.

## A proposed order for the corrections

| Group | Findings | Must be done before | Size |
| --- | --- | --- | --- |
| **1. First steps** | M04, H10, L01; VT-LIST-02 (M13) | **A1** | Small, text |
| **2. Scoring** | H01, M01, M02, M12, "counter at A2" of M15 | **A2** | The largest thought; H01 and M12 go to the maintainer |
| **3. Store** | S8-T7 merged; H12 second half, M18, M17, the planted case of H13 | **B1**, B2 | Small; with VD-51 and VD-81 |
| **4. Evidence** | M11, H11, M06, then H02, then H05 | **C0's freeze**, C1, C2, C3 | Medium. H05 is six rules |
| **5. Memory** | H03, M05, rest of M15, number 2 above | **B3** | Small; VD-85 |
| **6. Model, schemas, vectors** | H06, H07, H08, H16's length check, M07, M08, M09, number 1 above | **D2, D3, D5, E1, E2** | One piece of work, all runnable, perhaps 30 vectors *(guess)*. Can run beside 2 to 5 |
| **7. Several indexes** | H04, H17, M03, M19, L04 | **E1, E2** | Small, text |
| **8. Cutting and words** | M10, L02, L03, L05, rest of M13 | D1, C4 | Small |
| **9. Network** | H14, H15, H16's list, M14, M16 | **H1** to H3 | Design work and the maintainer; nothing waits for it now. Say in the text that it is open |

Groups 1 and 6 need no decision and can start at once. Group 2 decides when A2 begins.

**For the maintainer, together:** which changes of order by rounding are accepted (H01); the phone's bar (M12); C0's bars and gates (M11, M06); VD-81 widened to the mode `vector` (M18); whether a write into a folder named as synced is refused (M17); VD-85 with M05. **Later, with the network:** H14, H15, H16's list, M16.

## What I could not check

- Anything that needs the Zig engine, a device or GitHub. All statements on the engine are from its source.
- The review's external sources, and so L05.
- H01 for the title part and the logarithm, and H01 on the real question sets.
- The rows of its audits outside the sample, and claims 3 to 7, 16 to 18, 20, 21, 23, 25, 27, 28 and 33 as rows of their own.
