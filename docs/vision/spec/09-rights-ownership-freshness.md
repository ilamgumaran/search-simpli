# Part 9. Rights, ownership and freshness

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

Three questions stand behind every shared answer. **May this person see it? Who says so? How old is it?** This part fixes what a message must carry so that each has an answer. The place that holds the documents decides the first, before it ranks anything. One owner answers the second. A number, never a word like "fresh", answers the third.

## 1. Rights

**SPEC-RIGHTS-01.** The instance that holds the documents MUST leave out what the asker may not see before it filters, counts, scores or ranks.
*Why:* what is removed after ranking has already pushed something else out, and the gap can be seen.
*Test:* V-FETCH-002, V-TREE-023, V-TREE-037, `test_hidden_documents_change_not_one_byte`.

**SPEC-RIGHTS-02.** A document with labels MUST be visible only to an asker whose right holds every one of them; a document without labels is visible to everyone who may ask the partition at all.
*Why:* this is today's rule of the engine ([authorization](../../authorization.md)). Two readings of "labels" would open documents.
*Test:* V-ASK-001, V-TREE-023.

**SPEC-RIGHTS-03.** An instance asked about a partition or document the asker may not know of MUST answer exactly as if it did not exist.
*Why:* "you may not see this" tells that it is there.
*Test:* not testable by vector: the implementation compares both answers byte for byte; the codes `unknown_partition` and `not_found` stand for both cases on purpose.

**SPEC-RIGHTS-04.** Under one plan, one right and one state of what the asker may see, an answer MUST be the same, byte for byte, whether hidden documents are there or not, the partitions' `sequence` and the `data_digest` made from it excepted.
*Why:* scores, counts, the bound and the report can each betray a document.
*Test:* V-ASK-001, V-ASK-003; `test_hidden_documents_change_not_one_byte`, on 80 random trees with labelled documents taken out.

**What still leaks, known and not closed.** The partition's `sequence`, and with it `data_digest`, moves when only hidden documents change ([VQ-108](../open-questions.md)): an asker who sees it move while his own list stands still knows that something he may not see was written. A digest for each set of labels would close it; its cost stands under [SPEC-ANSWER-13](06-answer.md). And time tells something, as the repository has [recorded](../../authorization.md) for one case already.

**SPEC-RIGHTS-05.** Every `search`, `fetch`, `words`, `cards` and `changes` MUST carry the asker's right, signed by the realm's authority, and a receiver MUST refuse as `not_allowed` one that does not allow this message, is for another collection, has ended, does not name the receiver, is for another plan where the message has one, names a plan where it has none, or does not allow a wide question that is one; a message whose `rights` is `null` MUST be refused as `not_allowed` too, unless the receiver's card says `anyone_may_ask`, and a wide question even then.
*Why:* the default is nothing, so letting anyone ask is a thing an instance must have said, and not what happens when it said nothing. `anyone_may_ask` is true only if the owner of every partition it holds allows it. A right that fits only one plan is of little use to a thief. A message without a plan cannot be bound to one, so the right says instead which messages it opens: leave to count words is not leave to copy the documents.
*Test:* V-MSG-037 to V-MSG-042, V-MSG-054, V-MSG-055, V-MSG-058 to V-MSG-062, V-MSG-064 to V-MSG-066, V-MSG-069 to V-MSG-074, V-MSG-076 to V-MSG-081. The signature itself is not testable by vector here: the standard library of Python has none, and the kind is not chosen ([VQ-109](../open-questions.md)).

| Message | `allows` | `plan_id` in the right | Collection | Receiver, end | Time |
| --- | --- | --- | --- | --- | --- |
| `search` | `search`; `wide` too, if it is wide | the question's | the plan's | yes | `time_ms` |
| `fetch` | `fetch` | the message's, so that of the search | `collection` | yes | `time_ms` |
| `words` | `words` | `null` | `collection` | yes | `time_ms` |
| `cards` | `cards` | `null` | `collection` | yes | none |
| `changes` | `changes`, and the owner's permission (rule 13) | `null` | `collection` | yes | none |
| `hello`, `cancel` | no right: `hello` tells nothing but the card; a `cancel` counts only on the connection that brought the question | | | | |
| `erase` | no right: the owner's own signature over the message | | | | |

What a receiver does for a message without a plan is still bounded by the right's `labels`: `words` counts, and `cards` and `changes` tell, only what those labels show.

**SPEC-RIGHTS-06.** A right SHOULD end within minutes, and a receiver MUST judge its end by its own clock.
*Why:* a right cannot be called back. So it must be short.
*Test:* V-MSG-037, V-MSG-038, V-MSG-059. This is the only place where a clock decides something ([VQ-20](../open-questions.md)).

**SPEC-RIGHTS-07.** A merger MUST pass the asker's right on unchanged and MUST NOT use its own in its place.
*Why:* a merger that may see more would lend its eyes to everyone who asks it.
*Test:* not testable by vector: a trial network with a merger that has more rights than its asker.

**SPEC-RIGHTS-08.** Counts of words or documents MUST be given only over what the asker may see, and an instance that holds back counts of small groups MUST say so always and not only when it does.
*Why:* the weight of a rare word would otherwise tell that a hidden document holds it.
*Test:* V-MSG-005, V-MSG-012 for the form; that counts leave out the hidden is tested in the implementation, as today's scoped statistics are.

**SPEC-RIGHTS-18.** The owner of a partition MAY declare the closed list of labels its documents can need, MUST then not publish a document with another label before the list is changed, and that list MUST NOT be worked out from the documents that are there.
*Why:* with the list, an answer can say truthfully that nothing was held back. If it were computed, it would change on the day a hidden document came or went, and tell of it.
*Test:* V-ASK-002, V-ASK-003; that the list is not computed is asked in review.

The list travels to copies in `changed`, as `label_list`; `null` there means not declared. A changed list is a new state of the partition.

How such counts are added up over many partitions, without someone seeing them all, is open ([VQ-24](../open-questions.md)).

## 2. Ownership

**SPEC-RIGHTS-09.** Every partition MUST have exactly one owner at a time, and only the owner writes it (assumes VD-05 as recommended).
*Why:* two writers make two truths, and a search engine cannot say which is right.
*Test:* not testable by vector: a trial network with an owner that comes back from a long pause.

**SPEC-RIGHTS-10.** Each published state of a partition MUST have a higher (`term`, `sequence`) than the one before; `term` rises when the owner changes; and an instance that has seen a term MUST refuse changes of a lower one.
*Why:* the pair orders everything about a partition, without a clock, and an old owner cannot overwrite the new.
*Test:* not testable by vector, since it needs an instance with a memory: a trial network. The order of pairs is tried under rule 12.

**SPEC-RIGHTS-13.** An instance MUST hold a copy only with the owner's permission, which is none unless given, and MUST apply the labels that came with the documents.
*Why:* what leaves a device is its owner's to decide. A copy is as private as its most careless holder.
*Test:* V-MSG-014, V-MSG-070 for the form; the permission is not testable by vector and is asked in review.

**SPEC-RIGHTS-14.** A copy that is told to `erase` MUST remove the documents from what it can find and from what it stores, and answer with what is done and what is kept and why; an owner that gets no answer MUST report the copy as not confirmed.
*Why:* a phone that is off erases nothing, and a person who asked to be forgotten should know.
*Test:* V-MSG-015, V-MSG-016 for the form; the removal is tested in the implementation.

**SPEC-RIGHTS-15.** A document past its `keep_until` MUST NOT be found, and a copy MUST remove it without being told.
*Why:* it works even if the owner is gone for good.
*Test:* not testable by vector: it needs time to pass. The implementation tests it with a clock it can set.

A document that by law must be *kept* until a day is a different wish; `erased` names it as the reason `keep_until`. That one word serves both is a fault of this draft ([VQ-110](../open-questions.md)).

## 3. Freshness

**SPEC-RIGHTS-11.** `age_seconds` MUST be the time since the serving copy last knew itself to be current with the owner, measured by its own stopwatch, plus the age the owner's message then stated; an owner's own age is 0.
*Why:* clocks of two devices are never compared, so a wrong clock harms no one.
*Test:* V-MSG-006 for the form; the measuring is tested in the implementation.

**SPEC-RIGHTS-12.** A partition whose copy does not meet the question's `fresh` MUST NOT be searched and MUST be counted as `too_old`: with `max_age` its age is at most `seconds`; with `at_least` its (`term`, `sequence`) is not before the pair named, term first.
*Why:* the asker chose. An old answer passed off as new is worse than none.
*Test:* V-FRESH-001 to V-FRESH-007, V-CHILD-010.

To see one's own writes, a device asks with `at_least` and the pair it was given when it wrote.

## 4. Text and trust

**SPEC-RIGHTS-16.** Text brought by `passages` MUST be handed on as quoted material with its origin, never as an instruction, and no instance MUST ever act on what it says.
*Why:* a document can contain "ignore your orders". The engine finds; it does not obey.
*Test:* not testable by vector: the schema keeps text in a field of its own, and an application for language models is tested with planted text.

**SPEC-RIGHTS-17.** With the option `signed`, the leaf that serves a passage MUST sign the canonical form of its row, without `signature`, together with the `plan_id`, and the asker MUST drop a hit whose signature does not fit.
*Why:* it makes a merger's change of text or origin visible. It does not make a lying leaf honest.
*Test:* V-MSG-008 for the form; the bytes to be signed are tried under SPEC-MSG-07; the signature needs a library and is not run here.

## If VD-05 is decided otherwise

See [part 2](02-data-model.md): rules 09 to 12 lose their ground.

**If VD-06 is decided otherwise** (strangers from the start): rule 05 needs an authority that strangers share, and there is none.

## What changed from the outline

- The outline marked the missing with `undisclosed: true`. It would have told that something is hidden. See SPEC-ANSWER-16.
- `own_writes` became a case of `at_least`; one rule does both.
- That a right names its receivers, and that the receiver checks it, is written out.

**Weakest point, by its author.** The part about signatures. It names what is signed and not with what, and nothing of it ran. A reader who knows the field should take it apart before anyone builds it.
