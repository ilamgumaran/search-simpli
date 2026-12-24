# Part 6. The answer

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

An answer has two halves. The first is the list: which places in which documents, in which order, and where each came from. The second is the report on the search itself: how many parts were asked, which did not answer, and whether those could have changed the list. The second half is what
tells "there is nothing" from "nothing was found where we could look". An answer without it is not an answer under this specification.

## 1. The list

**SPEC-ANSWER-01.** An answer MUST have the form of [`answer.schema.json`](schemas/answer.schema.json), the same from a leaf and from a merger.
*Why:* a parent need not know which of the two it spoke to; so any depth of tree works.
*Test:* V-MSG-006, `test_the_model_writes_answers_its_own_schema_takes`.

**SPEC-ANSWER-02.** Hits MUST stand in one list for each channel the plan asks, `words` or `vectors`, in the order of SPEC-MERGE-02.
*Why:* the two kinds of score have no common measure.
*Test:* V-MSG-051, V-MSG-056, V-TREE-027.

**SPEC-ANSWER-03.** An answer MUST repeat the `plan_id` it was computed under, and an asker MUST drop an answer that names another.
*Why:* "same plan, same data, same answer" can only be checked if the answer says which plan.
*Test:* V-MSG-006, V-CHILD-003 for the field; that an asker drops it is not testable by vector, and is tried by a hostile leaf in a trial network.

**SPEC-ANSWER-04.** The partitions that hits refer to MUST stand once, in a table sorted by identity, and a hit MUST name its partition by its row there.
*Why:* identities are long. With them a hit takes about 400 bytes of JSON, without them about 150 (the vision's arithmetic).
*Test:* V-MSG-047, V-MSG-048.

**SPEC-ANSWER-05.** Every hit MUST carry the document's key, hash and `side` (SPEC-DATA-17), the passage's number, the lines when the document has lines, its score, its order values, its group if the plan caps by group, and in the list of words the evidence of rule 07.
*Why:* this is the origin down to the place in the document, and all a merger needs to put the hit in order.
*Test:* V-MSG-006, V-MSG-052, V-MSG-053.

**SPEC-ANSWER-06.** Every row of the table MUST name the partition, its owner, the instance that served it, the owner's term and sequence number, and the age of the copy.
*Why:* who says so, from which state, and how fresh: the three questions a careful reader asks of a source.
*Test:* V-MSG-006.

**SPEC-ANSWER-07.** The evidence MUST hold, for every word of the plan found, its group, its number in the group and its count, with the lengths of the fields, so that anyone holding the plan can compute the score again; an asker SHOULD do so and MUST drop a hit whose score its own counts do not give; the evidence holds what made this passage's score, a title's counts only where the bonus was given, and does not prove that the document passes the plan's `must` or its filters.
*Why:* a wrong or invented score is found by arithmetic. Invented **counts** are not; for that there is the signed text (SPEC-RIGHTS-17). A passage that is a hit because its document's title holds a required word, while the bonus went to another passage, shows nothing of that word (V-TREE-015).
*Test:* V-REC-001 to V-REC-003, V-CHILD-028 to V-CHILD-031.

**SPEC-ANSWER-08.** `also_at` MUST name the other partitions in which the same result was seen, the first eight by their bytes.
*Why:* the reader should learn that a file lies in three places. The list holds what was *seen*: a copy cut at a lower level is not in it.
*Test:* V-TREE-008.

**SPEC-ANSWER-09.** `exact` MUST be true if and only if `why_not_exact` is empty, and that list MUST hold every reason that applies of: `approximate`, `cap_ran_out`, `fewer_than_k`, `moved`, `ranks_only`, `repeat_dropped`, `rescored`, `score_refused`, `unlike_doubles`.
*Why:* a bare "not exact" cannot be acted on. `exact` speaks of the parts that **answered**; what the others might have changed is rule 15.
*Test:* V-MSG-046, V-PAGE-004, V-TREE-013, V-UNL-001, V-CHILD-028 to V-CHILD-032.

| Reason | Said by | Means |
| --- | --- | --- |
| `approximate` | a leaf | Candidates were found by a method that may miss some, such as a graph of vectors |
| `fewer_than_k` | leaf or merger | It sent fewer than it had, on request or for lack of room |
| `rescored`, `ranks_only` | a merger | Parts came from an unlike engine |
| `unlike_doubles` | a merger | Two copies of one result claim different scores or groups. No honest pair does |
| `cap_ran_out`, `moved`, `repeat_dropped` | the asker | See [part 7](07-merging.md) |
| `score_refused` | whoever drops a hit, asker or merger | A hit fell under SPEC-ANSWER-07, or stood above the plan's bound: the list may lack a hit that the dropped one pushed out |

**That a list from which a hit fell is not `exact`, and the ninth word `score_refused`, are working assumptions** ([VQ-325](../open-questions.md)). The list was cut at `k` with the false score in it, so an honest hit may have been left out below, and an empty list would read as "nothing matches". The other way is to count the whole child as `invalid` (SPEC-MERGE-18): it needs no new word, and goes against list B's own sentence that one hit falls and not the whole answer. A merger that drops does so before it joins; one that does not recompute passes such a hit on as it came, keeps every MUST, and is not measured by V-CHILD-028, 030 and 031, which show a receiver that recomputes. Whether an asker of a peer it does not trust MUST recompute, and not only SHOULD, is [VD-06](../decisions.md).

## 2. The completeness report

**SPEC-ANSWER-10.** The report MUST count every partition the question was to cover in exactly one of ten states, and `known` MUST be their sum (assumes VD-04 as recommended).
*Why:* a sum that must hold leaves no room for a part to go missing quietly.
*Test:* V-COVER-001, V-COVER-002, V-COVER-007, V-COVER-008, V-MSG-044, V-MSG-050.

| State | Means | Missing? |
| --- | --- | --- |
| `answered` | Searched whole | no |
| `skipped` | Shown to hold nothing that can match | no |
| `partial` | Searched in part, then stopped | yes |
| `not_asked` | Left out by choice, such as a router's | yes |
| `too_old` | Its copy did not meet the demand for freshness | yes |
| `late` | Asked; no answer in time | yes |
| `unreachable` | Nobody holding it could be reached | yes |
| `refused` | Would not answer | yes |
| `mismatch` | Could not run this plan or speak this protocol | yes |
| `invalid` | What it sent broke a rule of this specification | yes |

**SPEC-ANSWER-11.** A merger MUST add its children's numbers state by state, together with the documents known and covered, and its own.
*Why:* the report at the top is then true for the whole tree, and does not depend on its shape.
*Test:* V-COVER-001, V-COVER-002, V-COVER-014.

**SPEC-ANSWER-12.** `map_complete` MUST be false when the sender knows, or cannot rule out, that partitions of the asked collection exist which it does not know, and an application MUST NOT then show a share of the whole.
*Why:* a percentage of an unknown number is invented.
*Test:* not testable by vector: what an instance cannot know is not in its input. A reviewer asks where the map came from; the model joins the flag by "all must be true".

**SPEC-ANSWER-13.** `data_digest` MUST be the sum, modulo 2^256, of the SHA-256 of `[partition, term, sequence, "whole"]` in canonical form over the partitions in state `answered`; and two answers with the same `plan_id` and the same `data_digest`, to askers who hold the same labels, to questions with the same `beat`, with no part `partial`, MUST hold the same lists, byte for byte in canonical form, as far as a list is `exact` in both.
*Why:* it says in 32 bytes which state of which data was searched. The promise behind it makes the second principle something anyone can check on two messages. A sum does not depend on the order. A list that is not `exact` says itself that chance or a lack of room had a hand in it.
*Test:* V-ASK-001, V-COVER-001, V-COVER-002, V-PAGE-003, V-BEAT-001, V-BEAT-002, `test_the_promise_of_equal_lists_needs_the_same_beat`.

**What else a question says, and why it is not in the promise.** `beat` lets a child leave hits out (SPEC-MERGE-13), and it stands in the envelope and not in the plan, so `plan_id` does not show it. `cover`, `fresh`, `reach`, `time_ms` and `depth_left` change only *which* parts answer: then the digest differs, or a part is `partial`. `id`, `extra` and the rest of the right change no list.

**The labels are part of the promise.** The digest speaks of the data and not of what an asker may see: V-ASK-001 has one plan, one digest and two lists, since one asker holds a label the other lacks. An answer does not name the labels; each asker knows his own. The other choice is a digest over the documents this asker may see. It would also close the leak named under [SPEC-RIGHTS-04](09-rights-ownership-freshness.md). Its cost, by arithmetic: a leaf
must keep, for each set of labels in use and each state, a sum over the hashes of the documents visible to that set. Kept up as a running sum it is 32 bytes a set, and one hash and one addition for each document changed and each set; made anew when a question brings a set not seen before, it reads 16 bytes of hash for each document, 1.6 MB for 100,000. It also shows the holder of a set whether anything *he* may see has changed, which he may know. Not taken here; the choice is in [VQ-108](../open-questions.md).

**SPEC-ANSWER-14.** `missing` MUST name the first 32 missing partitions by their bytes, each with its state and the most a hit of it could score, and `missing_bound` MUST be the largest such bound over all missing partitions, named or not; and a bound with the basis `plan` MUST NOT be lower than the bound SPEC-SCORE-12 computes from the plan, and an answer with a lower one is `invalid`.
*Why:* the list is for people and is cut; the bound is for the next rule and must not be. Whoever has the plan can work its bound out, so a lower one is a mistake or a lie, and it would let the next rule say `no` wrongly. What is known beyond the plan stands on a card and is said to.
*Test:* V-COVER-003, V-COVER-009, V-MSG-045, V-CHILD-018.

**SPEC-ANSWER-15.** Whether the missing parts could have changed the list MUST be worked out and MUST NOT be guessed: `no` if nothing is missing and the map is complete, or if the list is full, the order begins with the score or its step, and `missing_bound` lies strictly below the last hit's score or step; `no_as_of_cards` if that holds only by a bound taken from a card; `yes` in every other case, always for vectors, and, before all of these, for a list that says `score_refused` (a working assumption, [VQ-325](../open-questions.md)).
*Why:* "3 of 40 did not answer" alarms; "and none of them could have reached this list" settles it, when it is true. A card may be older than its partition, so what rests on one is said to.
*Test:* V-COVER-003 to V-COVER-006, V-COVER-010, V-COVER-013, V-CHILD-014, V-CHILD-028 to V-CHILD-032, `test_the_flag_no_is_never_wrong`.

The bound of a missing part is that of SPEC-SCORE-12 when nothing else is known. It lies above every score the plan can give, so from the plan alone a missing part always gives `yes`; only a card can give `no_as_of_cards`, and `no` is left for an answer from which nothing is missing. How often a card helps is not known ([VQ-103](../open-questions.md)).

**SPEC-ANSWER-16.** An answer MUST say `undisclosed: none` only if every partition that answered has a declared list of labels (SPEC-RIGHTS-18) and the asker's right holds all of them, MUST say `possible` in every other case, whether or not anything was in fact hidden, and MUST NOT say that something *was* hidden.
*Why:* a principle and a rule meet here: nothing is missing in silence, and a hidden document leaves no trace (SPEC-RIGHTS-04). Read to the letter they contradict each other. The way out is to speak of the asker's rights, which the asker may know, and never of the documents, which he may not.
*Test:* V-ASK-002 to V-ASK-004, V-TREE-023, `test_hidden_documents_change_not_one_byte`. The flag is worked out from the right and the declared list alone; that an engine does not look at its documents for it is asked in review.

**SPEC-ANSWER-18.** Every facet in an answer MUST say in `over` what its counts are over: `all` when no partition is missing and the map is complete, and otherwise `answered`; and a sender MUST NOT raise a count for a part that did not answer.
*Why:* "at most 40 boots" is false when a shop did not answer. A guess at what it holds would not make it true. The counts stay true of what was searched, and the word says so. In both cases they are over what the asker may see.
*Test:* V-MSG-075, V-TREE-046 to V-TREE-048.

A partition may be counted as `skipped` only if it holds nothing that can match **and** nothing that a facet of the plan would count; with `own_filter: left_out` a facet counts more than what matches. A part that holds such documents must be asked.

**SPEC-ANSWER-17.** An application that shows or passes on an empty list MUST keep apart "nothing matches in all that was asked" and "nothing was found in what answered", and for a language model MUST say it as a sentence.
*Why:* a model that reads an empty list as "does not exist" will tell a person so.
*Test:* V-COVER-011, V-COVER-012 for the difference in the message; the sentence is not testable by vector, and is checked in the application's own tests.

## 3. What the reader of an answer checks

A schema says which fields an answer has. It cannot say whether the numbers in it are possible, nor whether they answer *this* question. So there are two more looks: one that needs nothing but the answer, and one that needs the question.

**SPEC-ANSWER-19.** A receiver MUST refuse as `invalid` an answer that contradicts itself, and it does so when one of the sentences in list A is false.
*Why:* a false report does the most harm where nobody looks: a bound of 0 over missing parts would say that nothing missing could have changed the list.
*Test:* V-MSG-087 to V-MSG-101, V-CHILD-013, V-CHILD-014, V-MSG-108; `test_an_honest_answer_passes_every_check`.

**A. What must be true of any answer:**

- Each channel has at most one list; a list's `exact` agrees with its reasons, and `rescored` and `rank` are among them for a list of that merge class.
- Hits of words carry evidence and hits of vectors none; a score is of its list's kind; the first line is not after the last; no result stands twice (SPEC-MERGE-03).
- The table of partitions is sorted, and each stands once. A hit's own partition comes first by its bytes, then `also_at`, sorted, each once, all in the table.
- The table has no more rows than `answered` and `partial` together, and no row of it is named in `missing`, unless as `partial`.
- `known` is the sum of the ten states; `documents_covered` is not above `documents_known`. If no part answered in full, `data_digest` is 0; if none answered even in part, nothing is covered and `oldest` is `null`; if one answered in full, `oldest` is not `null`, and no row of the table is older; an age that is not known counts as older than any (SPEC-RIGHTS-11).
- `missing` has as many rows as there are missing parts, or 32 if there are more, sorted, each partition once, and of no state more than its number. `missing_bound` stands exactly when a part is missing, is not below the bound of any row, and says `card` if a row does.
- In a facet each value stands once, its least is not above its most, and `over` agrees with the report (SPEC-ANSWER-18).

**SPEC-ANSWER-20.** Whoever sent a question, the asker or a merger to its child, MUST refuse as `invalid` an answer that does not fit the question, and it does so when one of the sentences in list B is false.
*Why:* only the sender knows the plan, the cover and the demand for freshness. The receiver of an answer cannot check what it was not told, so this is not a part of the checks of a message.
*Test:* V-CHILD-002 to V-CHILD-012, V-CHILD-017 to V-CHILD-032; `test_an_honest_answer_passes_every_check`.

**B. What must be true of an answer to this question:**

- `plan_id` is that of the plan sent; the lists are those of the channels the plan asks for, words first; the facets are the plan's, in its order, with their ranges or no more values than `most`.
- `known` is the number of partitions in the cover, and every partition named anywhere in the answer is one of them.
- No list is longer than `k`. Its hits stand strictly in the order of SPEC-MERGE-02 and after the cursor's place, but for a list of the class `rank` (which no question of this version takes). Each has one order value for each value in the order.
- No group has more hits than the cap allows, those shown on earlier pages counted; without a cap `group` is `null`, and with a cap by `document` it is the key.
- No bound with the basis `plan` is lower than the plan's own (SPEC-ANSWER-14).
- `id` is that of the question, and the sender is the child that was asked, as the connection proves it (SPEC-MSG-20).
- A list is of the merge class the question asked for, which in this version is `score`.
- Every row of the table, and with `max_age` also `oldest`, meets the question's `fresh` (SPEC-RIGHTS-12).
- The evidence speaks of words, titles and fields the plan has, each word once and with a count above 0. Whether the score comes out of it is SPEC-ANSWER-07; there one hit falls, and not the whole answer.
- No score of words is above the bound of SPEC-SCORE-12; a hit above it falls, as under SPEC-ANSWER-07, and not the whole answer. The bound matters only to a receiver that does not recompute, since no counts give a score above it.

**What these sentences do not reach.** `oldest` is one number for all parts of an answer; since no row may be older than it (SPEC-ANSWER-19), it is enough for `max_age` for the parts that answered in full; a part that answered in part names no age, is missing, and the flag says `yes`. With `at_least` an answer names no term and no sequence for a part without a hit, and nothing can check it ([VQ-310](../open-questions.md)). A child that says a false `oldest` is not found. No question of this version asks for a class other than `score`, so what a merger made of an unlike engine's parts (`rescored`, `rank`) is not taken by a parent or an asker above it; a question that names the classes it takes would belong to [VD-03 and VD-06](../decisions.md). The reference model checks the `id`; who sent an answer it cannot see.

What the asker still cannot see, because an answer does not say it, stands under [SPEC-MERGE-08](07-merging.md#3-one-path-for-each-partition).

## If VD-04 is decided otherwise

If a missing part should fail the whole question, the message stays and the asker turns any missing state into an error (`require_complete` in the vision). If missing parts need not be told, rules 10 to 17 fall, and with them the third principle.

## What changed from the outline

- Two states are new, `partial` and `invalid`. The independent reading found the sum left cases out; a part searched by half, or one whose answer was thrown away, had no place.
- The yes-or-no `missing_could_change_answer` has three values, because a bound from an old card is weaker than one from the plan.
- `over` is new in suite 0.3, and so is the declared list of labels behind `undisclosed`: the first text left the second to a reviewer, and the model always said `none`.
- `data_digest` is new. The age of the word counts left the answer: the asker made the plan and knows it.

**Weakest point, by its author.** The report is only as honest as those who write it. A merger that lies about a child it never asked is caught only if the child, or a second path, is asked. And `undisclosed: possible` will stand in most answers of a shared collection, and in every answer of a partition whose owner declared no list, where people may stop reading it.
