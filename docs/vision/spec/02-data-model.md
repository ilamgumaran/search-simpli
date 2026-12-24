# Part 2. The data model

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

Before two instances can speak about documents, they have to mean the same by "a document", "the same document" and "where it is". This part names the things. A file on a phone and a pair of boots in a shop are both **documents**. Each has a name that stays, a content, some values, and labels that say who may see it.

## 1. The things and how they contain each other

```text
Realm
└─ Collection     name, fields, values, analyser, cutter; version of that declaration
   └─ Partition   identity, one owner, term, sequence
      └─ Document key, hash, kind (file | record), fields, values, side values, labels, keep-until
         └─ Passage number, field, lines, section, text
```

**SPEC-DATA-01.** A collection MUST be declared in the form of [`collection.schema.json`](schemas/collection.schema.json): its fields, its values with their kinds, the title field, the analyser, the cutter, the model of its vectors, and `fields_version`.
*Why:* a plan names all of these, and an instance must be able to tell whether it can run it.
*Test:* V-PLAN-001, `test_the_declarations_and_the_hashes_in_the_vectors_are_right`.

**SPEC-DATA-02.** Every change of a declaration MUST raise `fields_version`, and no version MUST ever mean two things.
*Why:* a price in cents under version 3 and in euros under version 3 would be compared in silence.
*Test:* not testable by vector: the collection's owner keeps the declarations, and a trial network changes one while questions run.

**SPEC-DATA-03.** Every document MUST lie whole in one partition, and every partition MUST belong to one collection.
*Why:* the title part adds something once per document; if its passages lay in two partitions, both would add it.
*Test:* not testable by vector: a rule for those who cut a collection. The form of `changed` has no way to send half a document.

## 2. Names and identity

**SPEC-DATA-04.** A document's key MUST stay the same as long as its owner calls it the same thing, MUST be unique within its partition, and is compared by its UTF-8 bytes.
*Why:* it is what a hit, a page and a removal hold on to.
*Test:* `test_any_tree_equals_one_sort` for the comparison; that a key stays is not testable by vector, and is the source's duty.

**SPEC-DATA-05.** A key SHOULD NOT tell more than the asker may know: where a path is private, the key is a keyed hash of it, and the path is a value or text shown with rights.
*Why:* the key travels in every hit and every cursor.
*Test:* not testable by vector: asked in review of whatever feeds the engine.

**SPEC-DATA-08.** A document's hash MUST be the first 32 hexadecimal digits of the SHA-256 of its `fields` and `values`, side values left out, as one object in canonical form (SPEC-MSG-07).
*Why:* it says whether two copies are the same content, without a clock and without asking. Prices change by the hour and would make every copy a new document.
*Test:* V-CAN-008. 128 bits are enough against chance; against someone who builds two contents with one hash, only the signature helps.

**SPEC-DATA-06.** Two documents with the same key, the same hash and the same side values are the same document and MUST give the same score, title, order values and group under one plan; a merger that sees another score or group says `unlike_doubles`.
*Why:* only then may one of two copies be dropped.
*Test:* V-TREE-042, V-UNL-001.

**SPEC-DATA-09.** Two documents with the same key and different hashes are two versions, and both MUST be able to stand in a list, each with its origin (assumes VD-05 as recommended).
*Why:* a file edited on two devices is a person's to settle. An engine that picks one by the clock loses someone's work.
*Test:* V-TREE-009.

The vision said both "same key: one stays" ([distributed search 12](../distributed-search.md#12-doubled-results)) and "the search shows both" ([writes 3](../writes-at-scale.md#3-who-owns-what)). With key **and** hash as the identity, both are true. The price: a copy that is behind shows an old version beside the new one. The row of its partition tells which is older, if both have one owner.

## 3. Values

| Kind | In JSON | Compared |
| --- | --- | --- |
| `tag` | text | equal or not, by bytes |
| `whole` | whole number from −(2^53 − 1) to 2^53 − 1 | as numbers |
| `decimal` | whole number; the scale stands in the declaration | as numbers |
| `day` | days since 1970-01-01, without a zone | as numbers |
| `instant` | milliseconds since 1970-01-01T00:00:00Z | as numbers |
| `yes_no` | `true`, `false` | equal or not |

**SPEC-DATA-07.** A decimal MUST be sent as a whole number with the scale of the declaration, never as a fraction.
*Why:* 19.99 is not a binary number. 1999 with scale 2 is exact.
*Test:* V-PLAN-033.

**SPEC-DATA-10.** The declaration MUST name how documents are cut into passages, and two instances with one `cutter` MUST cut the same document into the same passages.
*Why:* passages are what is counted, scored and pointed at. Cut otherwise, one file gives two different scores.
*Test:* V-PLAN-008 for the refusal; equal cuts by the vectors of [part 13](13-passages.md) and the chunking goldens in [`fixtures/`](../../../fixtures/).

**SPEC-DATA-16.** A collection that holds vectors MUST declare their form, `whole` or `binary32`, beside their model, and all its vectors are of that form.
*Why:* the two forms give two numbers for one pair of vectors, and no list can hold both.
*Test:* V-PLAN-058, V-PLAN-061.

**SPEC-DATA-18.** A field declared with `once` MUST stand in the first passage of its document and in no other, and whatever is counted for it, the units that hold a word, all units and their mean length, is counted in documents.
*Why:* a file has one name. If the name stood in every passage, a long file would hold its words many times, and a search in names would give the file many times.
*Test:* V-TREE-053, `test_a_plan_keeps_todays_order_for_both_and_for_filename`.

**SPEC-DATA-12.** A side value MUST be declared as such, carries the partition's sequence number at which it last changed, and MUST NOT be part of the hash, a group or a cap; and a change of a side value is a new published state of the partition like any other (SPEC-RIGHTS-10).
*Why:* it may change without a new version of the document, so two copies may differ in it for a time. If the partition's sequence stood still, two answers with one digest could stand in two orders, and SPEC-ANSWER-13 would be false.
*Test:* V-PLAN-049, where such a group is refused; the hash is that of SPEC-DATA-08.

**SPEC-DATA-17.** A hit MUST carry `side`: `null` when its document has no side values, and otherwise the first 32 hexadecimal digits of the SHA-256 of the object of all its side values, name to value, in canonical form; and two copies whose `side` differs are two results, each with its origin (assumes VD-36 as recommended).
*Why:* a plan can order and filter by a side value, so two copies with unlike prices stand at two places of the order. If they were one result, which one stays would depend on who met whom first, and with it the answer on the shape of the tree.
*Test:* V-TREE-042 to V-TREE-045, `test_copies_with_unlike_side_values_give_one_answer_for_every_shape`.

The price is honest and visible: while a copy lags behind, a thing whose stock changed is shown twice, also to a question that does not ask for stock. A cap of one hit per `document` joins the two again, since a key is no side value (V-TREE-045). The other way, to compare only the side values a plan names, shows less twice and makes identity depend on the plan; it is not taken here.

## 4. Partitions, copies, origin

**SPEC-DATA-11.** Everything said about a partition MUST name the owner's `term` and `sequence` it speaks of.
*Why:* a card, a copy and an answer may each be of another moment. The two numbers say which.
*Test:* V-MSG-012.

**SPEC-DATA-13.** A change of a partition MUST carry documents whole, with labels and `keep_until`, and the keys removed.
*Why:* a copy that gets the text without the labels shows it to everyone.
*Test:* V-MSG-014.

**SPEC-DATA-14.** The hash that travels with a document MUST be recomputed by whoever stores it, and a document whose hash does not fit MUST be dropped and the change asked for again.
*Why:* damage on the way is found before it is searched.
*Test:* V-MSG-014, `test_the_declarations_and_the_hashes_in_the_vectors_are_right`; the asking again is tested in a trial network.

**SPEC-DATA-15.** A result MUST be traceable to partition, owner, term, sequence, document key, hash, passage and, where the document has lines, the first and last line.
*Why:* "where does this come from" must have an answer that a person can walk to.
*Test:* V-MSG-008.

A **record** has no lines; its origin ends at the field and the passage. Page numbers of a scanned paper are not in this version ([VQ-107](../open-questions.md)).

## If VD-05 is decided otherwise

If several instances may write one partition, `term` and `sequence` no longer order its changes. Every rule that speaks of "the owner's" number (11, SPEC-RIGHTS-09 to 12, SPEC-ANSWER-13) needs another ground, and rule 09 needs a way to merge.

## What changed from the outline

- Identity is key **and** hash; since suite 0.3 the side values too, so that copies of two ages are two results.
- Whole numbers end at 2^53 − 1, not 64 bits (SPEC-MSG-05).
- The scale of a decimal stands in the declaration, not in every number.
- The `cutter` is declared, like the analyser.
- "Dates have a zone, or are marked as having none" became two kinds, `day` and `instant`.
- The table of kinds says the lower end of whole numbers, which the schemas already held ([S8-T12](../../tasks/S8-T12.md)).

**Weakest point, by its author.** The key. Everything hangs on it staying the same, and a file that is renamed or moved has a new path. Whether it is then a new document is left to whoever feeds the engine, and two feeders will do it differently.
