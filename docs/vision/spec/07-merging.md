# Part 7. Merging

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

When a question goes to many places, many short lists come back, and somebody makes one out of them, perhaps in several levels: ten phones to a home server, ten home servers to one more. The promise of this part is simple to say. **The joined list is the list one machine would have given, had it held everything.** It keeps that promise
whatever the shape of the tree and whatever comes in first. Where it cannot, the answer says so and says why.

## 1. The rule

**SPEC-MERGE-01.** An instance that answers for several partitions MUST return the first `k`, by rules 02 to 05, of everything its children returned and everything it holds itself.
*Why:* a result among the first `k` of all is beaten by fewer than `k` others, so no level below can have dropped it.
*Test:* V-TREE-001 to V-TREE-003, V-TREE-028 to V-TREE-035, `test_any_tree_equals_one_sort`; that fewer than `k` is not enough, `test_half_of_k_is_wrong_somewhere`.

**SPEC-MERGE-02.** Hits MUST stand in this order: the entries of the plan's `order`, one after another; then the score, highest first, unless `order` named it; then the document's key, its hash, its `side` (`null` first) and the passage's number, each rising; keys are compared by their UTF-8 bytes, and a document without a value stands after all that have one, whichever way that entry runs; and the score added here stands in the comparing and in the cursor's place, not in the plan or its id.
*Why:* a tie left open is broken differently on two machines, and the loser may have been cut at a lower level. Languages also disagree on how to sort text.
*Test:* V-TREE-004 to V-TREE-007.

A `score_step` runs highest first, as the score does (V-TREE-007).

**SPEC-MERGE-03.** Hits with the same key, hash, `side` and passage are one hit, and each level MUST keep the copy of the partition whose identity is first by its bytes, noting the others in `also_at`; hits that differ in one of the four are not doubles, and each stands in the list with its own origin.
*Why:* otherwise ten copies of one file fill a list and push out nine real results. True doubles have equal scores and equal order values, so they stand at one place, and which is kept changes only the name of the partition.
*Test:* V-MSG-049, V-TREE-008, V-TREE-009, V-TREE-042, V-TREE-043.

**SPEC-MERGE-04.** When the plan has a `group_cap`, each level MUST walk down the order and leave out a hit whose group already has `most` hits above it, and MUST do this after doubles are removed and before cutting at `k`.
*Why:* a hit left out has enough better hits of its own group above it, and those still stand above it at every higher level.
*Test:* V-TREE-010, V-TREE-011.

**SPEC-MERGE-05.** A list MUST NOT be longer than the plan's `k` and MUST NOT be cut shorter, except as rule 13 allows or with a reason in `why_not_exact` (assumes VD-15 as recommended).
*Why:* the proof of rule 01 needs all `k`.
*Test:* V-TREE-001, `test_half_of_k_is_wrong_somewhere`.

**SPEC-MERGE-06.** A merger MUST NOT change anything in a hit, except its numbers into the table of partitions and its `also_at`.
*Why:* whoever checks a hit later must find what its leaf wrote.
*Test:* `test_any_tree_equals_one_sort`, which compares score, key, passage, partition and `also_at` of every hit.

**Why one cap is safe and two are not.** Three limits work together in the tree: one hit per identity, `most` per group, `k` in all. Each identity lies wholly inside one group and each group inside the whole. For limits nested like this, walking down the order and keeping what fits is exact over any tree. Two limits that **cross**, such as one per variant and one per
content, break it: the independent reader's example is V-TREE-012. So the tree has one cap, and the second waits.

## 2. The asker's own step

**SPEC-MERGE-07.** A second cap MUST be applied by the asker alone, after the merge, over the whole list of `k`, keeping the first `show`; the result is exact when `show` hits remain **or** the merged list was shorter than `k`, and otherwise carries `cap_ran_out` (assumes VD-24 as recommended).
*Why:* the first is the definition of the answer; in the second case there is nothing more to fetch.
*Test:* V-PAGE-005, V-TREE-012 to V-TREE-014, `test_the_second_cap_at_the_asker_is_exact_or_says_so`.

The outline called the answer exact only if enough hits remained. The second half of the "or" is new: a small collection would have carried a warning for ever.

**SPEC-MERGE-12.** The lists of words and of vectors MUST stay apart at every level of the tree, and lists of different merge classes MUST NOT be joined into one that is called exact.
*Why:* a place in one leaf's list says nothing about the place in the whole, and scores of two kinds have no common measure.
*Test:* V-TREE-027 for vectors, `test_any_tree_equals_one_sort` for words; V-CHILD-023 to V-CHILD-025 show that a list of a class nobody asked for is not taken; the rest of it, that classes do not mix, is not testable by vector, since only an instance that speaks to unlike engines has them: the model refuses it, and a reviewer looks for the label.

**SPEC-MERGE-14.** Words and vectors MAY be fused by the asker, after both lists are merged, and by nobody else (assumes VD-14 as recommended).
*Why:* the rank that fusion needs exists only once the whole list exists. *How* to fuse is left free; it changes no message.
*Test:* not testable by vector; a reviewer checks that no answer from a leaf or merger holds a list of any other channel, which the schema enforces.

The merge classes are those of the [vision](../distributed-search.md#10-when-one-ruler-is-not-possible): `score`, the only one this part makes exact; `rescored`, scores worked out again from the counts of an unlike engine; `rank`, taking turns. The last two always carry their reason, `rescored` or `ranks_only`.

## 3. One path for each partition

**SPEC-MERGE-08.** A parent MUST name to each child the partitions it is to cover, MUST NOT name one partition to two children, and MUST treat a child that answers for another partition, or whose coverage does not add up to what it was given, as `invalid`; a second copy asked in place of the first (a hedge) is not a second child, and exactly one of the two answers is taken, the other dropped and counted.
*Why:* once two branches have cut their lists, results of a stale copy cannot be taken out again; and a partition counted twice makes the report false. For the same reason there is one answer, or a noted silence, for each child asked, and neither more nor fewer.
*Test:* V-MSG-035, V-PATH-001 to V-PATH-004, V-CHILD-008, V-CHILD-009, V-PATH-005, V-PATH-006; a hedge is tried in a trial network.

The count of dropped answers is the merger's own. The coverage counts each partition once, whichever copy's answer was taken.

**What a parent can check of this, and what not.** An answer gives a *number* for each state. It names only the partitions its hits come from, the first 32 missing ones and the oldest. So a parent sees a wrong sum, a partition from outside the cover, and one that is named as searched and as missing. It does **not** see which partitions a child means by `answered` or by `skipped` when no hit names them. A child that searched one part twice and
another not at all, or that calls a part skipped that it never looked at, sends the same bytes as an honest one. `test_what_a_parent_cannot_see` shows it. A list of states, one for each partition of the cover, would let a parent check that every part has exactly one; it would still be the child's word. Whether to send it, and what it costs, is VQ-310.

**SPEC-MERGE-18.** A parent MUST make the checks of SPEC-ANSWER-19 and SPEC-ANSWER-20 on each child's answer before it joins it, MUST count every partition it gave to a child whose answer fails one as `invalid`, with the bound of the plan, and MUST let the answers of the other children stand.
*Why:* one false child must cost its own part and nothing else. Refusing the whole question would let any child end every question; joining what is false would spoil the hits of all.
*Test:* V-CHILD-001 to V-CHILD-015, V-CHILD-017 to V-CHILD-027; `test_an_honest_answer_passes_every_check`.

**SPEC-MERGE-11.** The joined answer, its cut counts and an answer labelled `unlike_doubles` excepted, MUST be the same for every shape of tree, every order of arrival, and when one child's answer arrives twice.
*Why:* then the shape can be chosen for speed alone. Every other freedom in this specification rests on this rule.
*Test:* V-TREE-001, V-TREE-028 to V-TREE-035, V-TREE-042, V-TREE-043, `test_any_tree_equals_one_sort`; a repeated answer carries the same `id` and child and is dropped by SPEC-MSG-19.

**SPEC-MERGE-13.** A child given a score in `beat` MAY leave out hits whose score, or coarse step if the plan's order begins with one, is strictly below it, and MUST NOT leave out one that equals it; if the plan's order begins with a value, `beat` has no effect.
*Why:* `k` hits at that score or better already exist, so those below cannot enter; an equal one can, by its key.
*Test:* V-BEAT-001, V-BEAT-002, `test_the_score_to_beat_changes_nothing`.

**SPEC-MERGE-16.** A merger whose child is silent, late or refuses MUST answer in time with what it has and count each of that child's partitions in the state that fits; it MUST NOT fail as a whole, and MUST NOT leave the child out of the report.
*Why:* in a thousand parts one is always missing.
*Test:* V-COVER-002, V-COVER-008, V-COVER-011, V-COVER-012, V-CHILD-016.

## 4. Page two

**SPEC-MERGE-09.** A cursor MUST hold the plan's id, the place of the last hit the asker read (its order values, key, hash, `side` and passage, but **not** its partition), every group shown so far with its number, the digest of the data and that of the asker's labels (SPEC-PLAN-21); a page on which the asker read no hit MUST have no cursor, and the list has ended; a leaf MUST start strictly after the place and count the shown groups as used.
*Why:* a leaf that knows only the place sends again a variant that page one has shown. A place that named the partition would let a copy of the last hit, held in a later partition, open page two.
*Test:* V-PAGE-001, V-PAGE-002, V-PAGE-004, V-PAGE-005, V-PAGE-006, V-PAGE-007, `test_pages_equal_one_long_list`, `test_what_a_cursor_must_hold`.

**SPEC-MERGE-10.** The asker MUST label a page `moved` when the digest of its answer differs from the one in the cursor.
*Why:* something changed between the pages, so a result may be missing or shown twice. In a thousand partitions one always has; refusing would mean no page two at all.
*Test:* V-PAGE-003.

The asker also remembers what it has shown. It drops a result that comes again and says `repeat_dropped` (V-PAGE-004). That memory never travels. The cursor grows by one row per group shown.

**SPEC-MERGE-17.** A cursor MUST NOT hold more than 1,000 groups, nor be longer than 262,144 bytes in canonical form, and an asker whose next cursor would be MUST make none and say that the list goes on and which of the two limits ended it.
*Why:* groups left out of the cursor would come again on the next page as if new. A shelf of more than 1,000 variants, one hit each, ends there; a narrower question goes on. Names are up to 1,024 bytes, so 1,000 groups alone can take more than a whole message; without the second limit page two would be refused by every receiver.
*Test:* V-PLAN-067; `test_a_list_of_groups_too_long_for_a_cursor_ends`.

The length is that of the canonical form because the same cursor has another length in the JSON of every language. Its largest JSON, with every sign written as `\u` and four digits, is three times as long, 786,432 bytes, and still leaves a quarter of a message for the rest. By arithmetic a row takes the name and 22 bytes, so 1,000 groups fit if their names have 239 bytes on average. The limit itself is a **working assumption** (VD-90).

## 5. Counts over the tree

**SPEC-MERGE-15.** Each counted value MUST stand once, by the name SPEC-PLAN-17 gives it as a group, and MUST carry the least and the most it can be over the parts that answered, and each level MUST join them so that the truth over those parts lies between: the most is the sum of the children's most, where a child that did not list the value adds its `others_at_most`; the least is the sum of the least if the plan says the counts add up, and otherwise the largest of them.
*Why:* a leaf sends only its most frequent values, so a rare one may be missing from its row, and a document in two partitions would be counted twice. Under two names, `1` and `1.0`, one value would be two rows, each with half the count.
*Test:* V-TREE-024 to V-TREE-026, V-TREE-038, V-TREE-046, V-TREE-054, V-TREE-055, `test_counts_hold_the_truth_between_least_and_most`.

In a facet without ranges, rows stand by their counts, highest first (V-TREE-024; which count decides where least and most disagree is [VQ-338](../open-questions.md)), and rows with the same counts by their names' bytes, rising (V-TREE-036, V-TREE-055); `most` cuts from the end of that order, and `others_at_most` is not below the count of any value cut off (V-TREE-025).

Unlike the list of hits, a cut count **does** depend on the tree: another shape may give a wider interval. Both intervals are true. With no value cut, all shapes agree.

## If VD-24 or VD-15 is decided otherwise

*VD-24, two caps in the tree:* no rule can make it exact; every such answer would carry a reason. *VD-15, fewer than k by default:* rule 05 would need a loss that the answer states, and `exact` would seldom be true. *VD-14, fusion in the tree:* rules 12 and 14 fall and so does the equality with one index for any question with vectors.

## What changed from the outline

- **The partition left the order.** The outline ends the order with it, and the vision's cursor holds "the place in the order". Together they repeat a result on page two. It now only chooses among copies.
- The **hash and the passage** entered the order and the identity: two passages of one document are two results, and one key may have two contents (SPEC-DATA-09).
- `best_not_sent` is gone. No rule used it; `why_not_exact` and the bound of missing parts do its work.
- Whether nested caps (per shop, and per variant inside the shop) could be allowed is [VD-55](../decisions.md), with [VQ-102](../open-questions.md).

- Since suite 0.3 copies with unlike side values are two results. Before, the model kept the best-ranked copy against rule 03, and what `also_at` named depended on the shape of the tree: a second reader found it in 212 of 3,338 random cases drawn with such copies. With the mended rule 3,362 cases from the same two seeds give one answer for every shape.
- Sentences added by [S8-T12](../../tasks/S8-T12.md) say the direction of a `score_step` and the order of a facet's rows, as the vectors already held them; no rule changed.

**Weakest point, by its author.** The proof needs a document to have one score and one group wherever it lives. A leaf that breaks this, by fault or on purpose, is noticed only when both copies meet at one merger; `unlike_doubles` then says so, and nobody says which copy was right. And between two pages a price that changes moves a thing in the order; only `moved` and `repeat_dropped` hint at it.
