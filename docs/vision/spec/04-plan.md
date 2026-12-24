# Part 4. The plan

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

A **plan** is a question after all thinking about it is done. A person types "waterproof boots under 100". The asker works out which spellings to look for, how much each word weighs, what is a filter and what is a wish, how to order and how many to bring. All of that is written into the plan. The places that hold the documents only carry it out. So
everyone computes with the same numbers, and "same plan, same data, same answer" can be true.

## 1. An example, whole

It is vector V-PLAN-001: boots, waterproof if possible, under 100 euros, in stock; best matches first in coarse steps, inside a step the shop's own ranking; one hit per variant; the brands counted.

```json
{
  "scoring": "bm25-w1",
  "collection": "boots",
  "fields_version": 3,
  "analyzer": "analyzer-v2",
  "cutter": "record-v1",
  "k": 50,
  "groups": [
    {
      "need": "must",
      "words": [{"field": "name", "term": "boot", "weight": 7.25}, {"field": "body", "term": "boot", "weight": 3.5}],
      "title": [{"term": "boot", "weight": 6.5}]
    },
    {"words": [{"field": "body", "term": "waterproof", "weight": 5.75}]}
  ],
  "norms": {"body": {"average": 210.0, "b": 0.75}, "name": {"average": 6.5, "b": 0.5}},
  "title_part": {"field": "path", "weight": 2.5, "average": 4.25, "b": 0.75, "asked": 2},
  "filters": [{"value": "price", "op": "below", "to": 10000}, {"value": "in_stock", "op": "is", "to": true}],
  "order": [{"by": "score_step", "step": 2.0}, {"by": "value", "name": "margin_rank"}, {"by": "score"}],
  "group_cap": {"by": "variant_of", "most": 1},
  "at_asker": {"show": 25, "cap": {"by": "hash", "most": 1}},
  "facets": [{"value": "brand", "most": 20, "counted": "groups", "adds_up": true}],
  "counts_version": "boots-2026-12-23"
}
```

A weight such as 1.2 is written `1.2000000476837158`, for a reason given in SPEC-MSG-06.

## 2. The fields

| Field | Type and range | Default |
| --- | --- | --- |
| `scoring` | Name with version, such as `bm25-w1`: 1 to 64 characters, lower-case ASCII letters, digits, `.` or `-`, a letter first | required |
| `collection` | Name, 1 to 128 characters | required |
| `fields_version` | Whole number from 1 | required |
| `analyzer`, `cutter` | Names with versions, 1 to 128 characters | required |
| `k` | 1 to 1,000 | required |
| `k1` | 0, or 2^-20 to 16 | 1.2 as binary32 |
| `norms` | Per field: `average` 2^-10 to 2^32, `b` 0 or 2^-20 to 1 | `{}` |
| `groups` | Up to 64. Each: `need` (`must`, `should`), `words` and `title`, each up to 32 | `[]`; `should`, `[]`, `[]` |
| in `words` | `field`, `term` (up to 1,024 characters), `weight` 2^-20 to 2^20 | all required |
| in `title` | `term`, `weight` | all required |
| `title_part` | `field`, `weight` 2^-20 to 1,024, `average`, `b`, `asked` 1 to 64 | `null` |
| `vector` | `model`; `form`: `whole` or `binary32`; `values`: 1 to 4,096 numbers of that form ([part 5](05-scoring.md#4-steps-bounds-vectors)) | `null`; `form`: `whole` |
| `filters` | Up to 32. Each: `value`, `op`, `to` | `[]` |
| `order` | 1 to 8 entries; `direction` is `ascending` or `descending`; `step` is binary32, 2^-10 to 2^20 | `[{"by": "score"}]` |
| `group_cap` | `by`: a value or `document`; `most` 1 to 100 | `null` |
| `at_asker` | `show` up to `k`; `cap`, always written: `null` or by `hash`, `most` 1 to 100 | `null` |
| `facets` | Up to 16. Each: `value`, `most` 1 to 1,000, `counted`, `adds_up`; `own_filter`: `counts` or `left_out`; `ranges`: 1 to 100 pairs, or `null` | `[]`; `counts`, `null` |
| `counts_version` | Name, 1 to 128 characters | `null` |
| `after` | A cursor | `null` |
| `extra` | An object, with anything in it ([SPEC-MSG-10](08-messages.md)) | absent |

The exact form is `plan` in [`search.schema.json`](schemas/search.schema.json). The limits are **first values**, chosen by the author and measured by nobody.

In a plan, the name of a field or of a value (`field`, `value`, `name`, and `by` in `group_cap`) is 1 to 64 characters of lower-case ASCII: a letter first, then letters, digits, `_`, `.` or `-` ([`search.schema.json`](schemas/search.schema.json)).

A number in a plan, such as a `to` or a `step`, is read as [SPEC-MSG-05 and SPEC-MSG-06](08-messages.md) say (V-MSG-086, V-CAN-009 to V-CAN-011, V-PLAN-016).

## 3. What a plan is

**SPEC-PLAN-01.** An instance MUST carry out a plan as it is written, and MUST NOT add, drop, correct or weigh a word itself (assumes VD-03 as recommended).
*Why:* a leaf that helps from its own dictionary gives scores no other leaf would give.
*Test:* V-MSG-001, V-PLAN-001, and every vector of the kind `tree`.

**SPEC-PLAN-02.** A field left out MUST mean the same as its default written out.
*Why:* two askers who mean the same should have one plan, and one `plan_id`.
*Test:* V-PID-001 to V-PID-005.

**SPEC-PLAN-03.** `plan_id` MUST be the SHA-256, in lower-case hexadecimal, of the plan with every default written out, in the canonical form of SPEC-MSG-07, and a receiver MUST refuse a question whose `plan_id` is not that.
*Why:* rights, cursors and answers are bound to it. A plan altered on its way no longer fits its id. Time, rights and depth stand outside the plan, in the envelope, so they do not change it.
*Test:* V-MSG-033, V-PID-001 to V-PID-006.

**SPEC-PLAN-04.** A plan with a field, an operator or a value this specification does not define MUST be refused as `invalid`, unless it stands under `extra` (assumes VD-17 as recommended).
*Why:* a filter ignored is a wrong answer that looks right.
*Test:* V-MSG-043, V-PLAN-002, V-PLAN-003.

A value of a collection is not meant here: a filter on a name that the collection does not declare is `cannot_run_plan` (V-PLAN-032), while a setting that this specification does not list, such as a third `own_filter`, is `invalid` (V-PLAN-057).

**SPEC-PLAN-05.** An instance MUST refuse, as `cannot_run_plan`, a plan whose `scoring` it does not have.
*Why:* a score by another recipe does not belong in the same list.
*Test:* V-PLAN-004.

**SPEC-PLAN-06.** An instance MUST refuse, as `cannot_run_plan`, a plan whose collection, `fields_version`, `analyzer` or `cutter` is not the one its data was made with.
*Why:* words made in another way do not match in silence: the plan looks right and finds nothing.
*Test:* V-PLAN-005 to V-PLAN-008.

The vectors tell two refusals apart. A plan broken by itself is `invalid` (V-PLAN-031, V-PLAN-034). In the vectors, a plan that is well formed and asks of this collection what it cannot do is `cannot_run_plan`: a norm, a filter or a cap on a name that the collection does not declare (V-PLAN-019, V-PLAN-032, V-PLAN-042), a title field that is not the collection's (V-PLAN-023), and a filter, an order, a cap or ranges that the value does not allow (V-PLAN-036, V-PLAN-040, V-PLAN-049, V-PLAN-056, V-PLAN-069). What they do not show is [VQ-333](../open-questions.md).

**SPEC-PLAN-07.** `k` MUST be from 1 to 1,000, and an instance that gives less than the plan asks MUST refuse as `too_expensive` rather than send fewer hits.
*Why:* a shorter list breaks the merge above it. The asker can read the limit in the instance's card.
*Test:* V-PLAN-009 to V-PLAN-011.

## 4. Words

**SPEC-PLAN-08.** A passage MUST be a hit only if every group with `need: must` has at least one of its words in the passage or in its document's title.
*Why:* "in the passage or the title" is what a reader expects: the page of a file named "Boots" need not say boots. That this is right for every collection is an open question ([VQ-104](../open-questions.md)).
*Test:* V-TREE-015.

**SPEC-PLAN-09.** A plan with neither groups nor a vector MUST return the first passage of every document that passes the filters, with score 0.
*Why:* a shelf in a shop is such a question: all boots in stock, by price.
*Test:* V-TREE-017 to V-TREE-022, V-TREE-039.

**SPEC-PLAN-10.** Every group MUST hold at least one word, no word twice for the same field, every weight in range, and a norm for every field it names.
*Why:* each of these would otherwise be read in two ways, or divide by nothing.
*Test:* V-PLAN-012 to V-PLAN-019.

**SPEC-PLAN-11.** Title words MUST be given with a `title_part` that names the collection's title field and an `asked` not below the number of groups with title words (assumes VD-22 as recommended, option A).
*Why:* `asked` counts the words of the question, also those no title holds; below that number the share would exceed 1.
*Test:* V-PLAN-021 to V-PLAN-023, V-TREE-015.

**SPEC-PLAN-12.** `average`, `b` and `k1` MUST lie in the ranges of section 2.
*Why:* SPEC-SCORE-05.
*Test:* V-PLAN-024 to V-PLAN-028.

**SPEC-PLAN-13.** A plan with a `vector` MUST name the model that made it and the form of its numbers, and an instance without the option `vectors`, with another model or with another form MUST refuse it as `cannot_run_plan`.
*Why:* nearness between vectors of two models means nothing, and two forms round differently.
*Test:* V-PLAN-029, V-PLAN-030, V-PLAN-048, V-PLAN-058, V-PLAN-061.

## 5. Filters, order, groups

**SPEC-PLAN-14.** A document MUST pass only if every filter holds, by the exact kind and value; and a document that lacks the value fails every filter except `exists` with `false`.
*Why:* "under 100" must not bring things without a price; whoever wants them asks for them.
*Test:* V-PLAN-031 to V-PLAN-036, V-PLAN-050, V-PLAN-051, V-TREE-017 to V-TREE-022, V-TREE-039, V-TREE-044, V-TREE-050, V-TREE-054.

For `is`, a `to` of another kind than the value's, such as a number for a tag, is refused as `cannot_run_plan` and is not read as a filter that nothing passes (V-PLAN-035).

| `op` | `to` | For kinds |
| --- | --- | --- |
| `is` | one value | all |
| `in`, `not_in` | 1 to 256 values | all |
| `below`, `above`, `at_most`, `at_least` | a whole number | `whole`, `decimal`, `day`, `instant` |
| `starts_with` | one text, not empty | `tag` |
| `exists` | `true` or `false` | all |

`not_in` is "none of these", for a shop that hides two brands. By the rule a thing without a brand fails it too. There is no "or" between filters except `in`, so "no brand, or not this one" cannot be asked; and there is no "must not contain this word" ([VQ-101](../open-questions.md)). A document has one value of a name, never several ([VQ-113](../open-questions.md)).

**SPEC-PLAN-25.** A filter `starts_with` MUST hold exactly when the UTF-8 bytes of the document's value begin with the UTF-8 bytes of `to`, with nothing folded or normalised, and MUST be refused for another kind than `tag` and for an empty text.
*Why:* it is how one folder of a tree is chosen. Whoever wants the whole folder and not its neighbour writes the stroke at the end; a leaf that adds one itself gives another answer than one that does not.
*Test:* V-PLAN-068 to V-PLAN-072, V-TREE-049, V-TREE-050.

**SPEC-PLAN-15.** `order` MUST hold each entry once, `score_step` with its `step`, `value` with its `name` and, if wanted, its `direction`, which is rising by default (`ascending` or `descending`, [section 2](#2-the-fields)); and a part an entry has no use for, such as the `direction` of a score, MUST be refused as `invalid`.
*Why:* an entry twice has no effect or a hidden one; both are mistakes worth telling. A score that asks to rise would be a wish passed over, and two ways of writing one order would give two plan ids.
*Test:* V-PLAN-037 to V-PLAN-039, V-TREE-005, V-TREE-006, V-PLAN-083 to V-PLAN-086.

**SPEC-PLAN-16.** A plan MUST NOT order by a value of the kinds `tag` or `yes_no`.
*Why:* the order of names depends on a language and its version.
*Test:* V-PLAN-040.

**SPEC-PLAN-17.** `group_cap` MUST allow at most `most` hits with one value of the field `by`, or of one document if `by` is `document`; a document without that value is in no group, `null` in its hit, and is never held back; the value MUST NOT be a side value; and the *name* of a group MUST be the text itself for a `tag`, `true` or `false` for `yes_no`, and for a number its decimal digits, with `-` before a negative one, no point, no exponent, no zero in front, and `0` for −0.
*Why:* things without a variant are not all variants of one another. One number written 1 by one leaf and 1.0 by another is one value for a filter and for the hash, so it must be one group. A side value may differ between two copies, and then the merge would not be exact.
*Test:* V-PLAN-041, V-PLAN-042, V-PLAN-049, V-TREE-010, V-TREE-011, V-TREE-045, V-TREE-051, V-TREE-054 to V-TREE-056, V-PAGE-006.

A name is only compared with names of the same value. That value has one declared kind, a row of the table in [part 2](02-data-model.md#3-values), so the tag `1` and the number 1 never meet. The empty text is a tag like any other.

**SPEC-PLAN-18.** `at_asker` MUST be read by the asker alone, and `show` MUST NOT exceed `k`.
*Why:* every other level would cut too soon ([part 7](07-merging.md)).
*Test:* V-PLAN-043, V-TREE-012.

**SPEC-PLAN-19.** A facet MUST say what it counts, `documents` or `groups`, and set `adds_up` only if what it counts never stands in two partitions, and an instance without the option `facets` MUST refuse the plan.
*Why:* "120 boots" and "120 variants" are different claims. Only whoever cut the collection knows whether something may lie in two parts.
*Test:* V-PLAN-044, V-TREE-024, V-TREE-040.

In a facet counted in `groups`, a group is that of the plan's `group_cap`, and a document that lacks the cap's value counts by itself (V-TREE-040).

**SPEC-PLAN-23.** With `own_filter: left_out` a facet MUST count the documents that pass the asker's rights, the plan's words and every filter except those on the facet's own value; with `counts`, the default, no filter is left out.
*Why:* whoever has ticked "blue" wants to see how many are red. Whoever counts what is on the page wants the other. Both are asked for, so the plan says which.
*Test:* V-PID-006, V-PLAN-057, V-TREE-036, V-TREE-037, `test_a_facet_without_its_own_filter_and_with_ranges`.

**SPEC-PLAN-24.** A facet with `ranges` MUST count, for each pair `[from, below]` in the plan's order, the documents whose value is at least `from` and less than `below`, where `null` leaves that end open, and list all of them, also those with 0; a pair that holds nothing or is open at both ends, more ranges than `most`, and ranges of a `tag` or `yes_no` MUST be refused.
*Why:* "up to 50, 50 to 100" is how a shop shows prices. An end that belongs to both neighbours would be counted twice by one builder and once by another.
*Test:* V-PLAN-052 to V-PLAN-056, V-TREE-038, V-TREE-040.

Ranges may overlap ("4 stars and more", "3 stars and more"), and a document is counted in each it lies in. In the answer the number of the range in the plan, from 0, stands where the value would.

**SPEC-PLAN-20.** `counts_version` SHOULD name the word counts the weights were made from.
*Why:* when two askers get different lists for the same words, this tells them why.
*Test:* V-PLAN-001 for the field; that the name is true is not testable by vector, and is checked by asking for those counts.

**SPEC-PLAN-21.** A cursor MUST be refused as `invalid` if its `plan_id` is not that of the same plan without a cursor, if its place does not fit the order, if its groups do not fit the cap, if its `labels_digest` is not that of the labels in the asker's right, or if the plan has a vector; a place fits when it has one entry for each entry of the order and the score, a binary32 number of 0 or more for a score, a whole number for a step, and a whole number or `null` for a value; and the groups fit when the plan has a `group_cap` or there are none, each name is a text and stands once, and each number is whole and from 1 to the cap's `most`.
*Why:* a place in one order means nothing in another, and a `null` where a score must stand has no place at all. A group shown minus one time would let one hit too many through. A cursor made under other labels points into another list. A page two of a fused list is the asker's to make, from longer lists.
*Test:* V-PLAN-045 to V-PLAN-048, V-PLAN-062 to V-PLAN-066, V-PLAN-073 to V-PLAN-082, V-MSG-103 to V-MSG-106.

`k` is part of the plan, and so of `plan_id`: every page of a list is as long as the first, and who wants another length begins anew. `labels_digest` is the SHA-256 of the asker's labels, each once, sorted by their bytes, as a list in canonical form; without a right, or with one that has none, it is that of the empty list. A new right with the same labels goes on with the old cursor. The digest does not name the labels, but whoever can guess them can check his guess, so a cursor is
no place to keep them secret from its bearer. **That the cursor carries this digest is a working assumption** (VD-90).

**SPEC-PLAN-22.** A plan beyond a limit of section 2 MUST be refused as `invalid` before any work is done on it.
*Why:* a limit that is checked late protects nothing.
*Test:* V-PLAN-020, V-PLAN-067 for the refusal; that no work came first is not testable by vector, and is checked by timing in the implementation's own tests.

## 6. The questions of a folder of files, written as plans

Today's engine searches files in three ways, `content`, `filename` and `both`, and narrows by roots and by the beginning of a path. Each is a plan like any other. Nothing new is needed of a leaf but the rules 25 and SPEC-DATA-18.

The collection declares the fields `body` and `filename` (`once`: the last part of the path without its ending, split into words), the title field `path`, and two values of the kind `tag`: `root` and `path`.

| Asked today | In the plan |
| --- | --- |
| `content` | A group for each word, with its spellings, in `body` and in `title`; `title_part` |
| `both` | **The same plan, and `group_cap`: `{"by": "document", "most": 1}`.** Nothing else (V-TREE-051, V-TREE-052) |
| `filename` | A group for each word as typed, in the field `filename` alone. No spellings, no `title_part`. No cap: the field stands once a document (V-TREE-053) |
| `roots` | Filter `in` on `root`: it chooses. What an asker *may* see is a matter of labels and not of the plan ([part 9](09-rights-ownership-freshness.md), [VQ-117](../open-questions.md)) |
| `path_prefix` | Filter `starts_with` on `path`, where the value begins with the root |
| `candidate_k` | Nothing. For words alone it changes no list today |

**What the weights are counted over is the asker's to say,** and stands in no rule: a filter does not change a weight by itself. That a prefix chooses and does not weigh is a working assumption for this engine ([VD-50](../decisions.md)).

**A question none of whose words is held anywhere.** Its groups would be empty, and a plan without groups is a shelf (SPEC-PLAN-09): it brings every document. So an asker who has words and finds none of them held does not send that plan; the answer is empty and is its own. Or it sends the typed word with any weight, and finds nothing.

**What stays outside,** and why: how `both` *reports* a hit. Today it says for each file whether its text or its name matched, the rank of each among 100 candidates, and which typed words stand where. None of that changes the list. The words of a hit can be read from its evidence; the ranks would need a second list from every leaf, only to be shown. An engine that wants them asks a second plan, of the form `filename`, and joins the two itself
([VQ-115](../open-questions.md)). The [design](../design/plan-and-scoring.md#both-and-filename-as-plan-and-loop) says how this engine keeps its report without that.

`test_a_plan_keeps_todays_order_for_both_and_for_filename` compares both plans with today's Python reference on J2's questions: the same files in the same order, 1,211 places for `both` and 188 for `filename`, scores within one part in a million, and the same passage but in 4 places of `both`, where two passages of one file score alike.

## If a decision is taken otherwise

- **VD-22, option B** (a new title rule): `title` and `title_part` leave the plan. The title is a field in `norms`, and each group names it among its `words`. Rule 11 falls, rule 08 loses "or in its document's title", and today's answers change.
- **VD-03** (weights at the leaf): `weight`, `norms`, `title_part.average` and `counts_version` leave the plan, and with them the equality of lists from two instances.
- **VD-17** (ignore what is not known): rule 04 falls, and an answer would have to list what was ignored.

## What changed from the outline

- `must` and `should` lists became `need` in one list of groups. The order in which scores are added has to be one order, and two lists have none between them.
- Rights, time, depth, `reach` and freshness moved to the envelope, so `plan_id` is simply the hash of the plan.
- `features_needed` is gone. It asked every sender to know what an older receiver might not know. Now anything unknown is refused, and what may be ignored stands in `extra`.
- A price limit is a whole number under the collection's declared scale, not a pair of number and scale.
- `not_in`, `own_filter` and `ranges` came later (suite 0.2), when this text and the [design](../design/README.md) were made one. Shops need all three. That counting leaves the own filter in by default is a **working assumption**: it is what the first model did.
- `cutter` is new. Two instances that cut one file into passages differently have different counts, lengths and places.
- Sentences and cells added by [S8-T12](../../tasks/S8-T12.md) say what the schemas and vectors already held; no rule changed.

**Weakest point, by its author.** The plan carries at most one cap, simple filters, no word that must be absent, and one value of a name for each document. Real shops want more: the independent reading lists price per store and category trees, and the design adds things that come in several sizes. Each can be added only with a new version, since what is unknown is refused.
