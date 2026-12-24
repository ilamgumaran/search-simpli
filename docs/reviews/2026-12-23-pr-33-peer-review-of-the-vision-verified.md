**MERGE WITH FOLLOW-UPS.** One before the merge: the web address on the review's line 414, which makes the repository's checks fail.

# Pull request 33 verified: the outside peer review of the vision, finding by finding (23 Dec 2026)

**Who.** Claude Opus 5.6 (`claude-opus-5-6`). The authors of the reviewed specification, design and test plan are the same model. So my agreement with those texts counts for little, and so does my opinion of them. What counts below is what was run, and the line that was opened.

**What.** Pull request 33 adds one file, [the peer review](../vision/reviews/2026-12-23-peer-review-openai.md), by a model of another vendor. It read `9e3f2e55`. I checked it on `e792293d`, which is the final `task/S8-T6` (`d7acd2ea`) with the review joined; the two differ only in the Report of a task file. "S8-T7" is the corrections task running beside this one; its rulings and its branch at `48fca11d` were read.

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
| Low (5) | 3 | 1 | 0 | 1 |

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

**H15, confirmed.** 1,000 receivers in `rights.for` pass the schema, 1,001 do not. The review's three sizes are right (6,891, 888,891 and 9,888,891 bytes). With names of 16 characters, 60,000 partitions already make 1,140,001 bytes, over the limit of a message. *Two things make it sharper:* the project's own VT-NET-16 asks 1,000 instances "in trees", and with the mergers that is over 1,000 receivers; and `distributed-search.md` section 2 promises "several thousand" managed devices.

**H16, confirmed.** Its script gives `1 1 1`, `2 1 2`, `1 2 1` and no refusal. Two faults in one: `merge` pairs parts and covers with `zip`, which drops the rest without a word (a fault of the model, two lines); and a part counted as `skipped` or `answered` without a hit is never named, so SPEC-MERGE-08's MUST cannot be carried out for it (a gap in the message). Inside one process (E1, E2) the set gives each part its name, so only the first matters there.

**H17, in part, Medium.** `find.zig` `rankedBefore` sorts by score first and by path after, so the opening sentence of `today-and-later.md` ("all others order by path or name one file") is wrong, and lists put one after another are not one index's order. The cursor holds the generation and a place, not the question. *Not confirmed:* that copies in several indexes change the totals. `Context.deduplicate` compares only passages with equal path that overlap in lines, and the path carries the root; which passages match does not depend on statistics either. So VT-SET-12, which asks for "the same places and the same totals", can pass, except where a word ending in `*` meets the limit of 1,000 words in one large index and not in seven small ones. *Mend:* the sentence, and in VT-SET-12 "as sets".
