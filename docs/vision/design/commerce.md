# Part e: commerce (phase 2)

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design.

## What it is for

A shop's customer types two words, ticks "in stock", "under 100", "blue", sorts by price, and expects right counts beside each choice and one line for a shoe that comes in twelve sizes. For that the engine must know more than text: values with a type. Everything here is one addition, **a file of values beside the text**, and one change in the loop, **looking at those values while walking the matches**.
An index without values has neither the file nor the look.

## What exists today, and what it lacks

| Need | Today | Lack |
| --- | --- | --- |
| Record with fields | A file cut in passages; `import-json` takes ready passages | No fields. The trial with one short passage a product: nDCG@10 0.6866, five long ones 0.5562 ([benchmark](../../relevance-benchmark.md)) |
| Filter | roots, labels, path prefix, tested for each match (`hybrid.inScope`) | No values |
| Facets, counts | none | All |
| Sort | by score | All |
| Variants as one result | none. S6-T27 (branch) has a cap for each file | A cap by a value |
| Synonyms | none. Groups of word forms exist | A list, and its place in the plan |
| Misspelling | `fuzzy-v1`, only when no visible passage or title holds the word | "addidas" stands in some text and hides thousands |

## The design

### Records

`apply_changes` takes a third kind of change beside "file with content" and "file waiting": **a record**.

```json
{"op": "put_record", "root_id": "shop", "path": "p/8841", "title": "Trail boot Kestrel, blue",
 "text": "Waterproof leather boot …", "values": {"price": 8990, "stock": 4, "brand": "Kestrel", "size": ["41", "42"], "product": "8841"}}
```

- `price` is 8990 with scale 2: a decimal is a whole number in every message and every plan (SPEC-DATA-07). A host may show 89.90; the engine never reads it.
- A record becomes **one passage** (cut only above 1,600 characters, as text is; the name and rules of that cutter are not fixed: [VQ-119](../open-questions.md)). Its key is its record path. It has no lines; a result names the key.
- `title` is stored as the first field of the record's text and marked, and feeds the title part in place of the file's name (`title_field.zig` takes the title from the record if there is one).
- A shop's index is its own folder ([VD-57](../decisions.md)).

### The declaration

Given when the index is made, kept in `meta`, at most 64 fields. The type of a field never changes in the life of an index; new fields may be added (their value is missing in old records).

```json
{"fields": [{"id": 1, "name": "price", "type": "decimal", "scale": 2, "side": true},
            {"id": 2, "name": "brand", "type": "tag", "facet": true, "search": true},
            {"id": 3, "name": "size",  "type": "tag", "many": true, "facet": true},
            {"id": 4, "name": "product", "type": "tag", "group": true}]}
```

Types, by the specification's names ([part 2](../spec/02-data-model.md)): `whole`, `decimal` (whole number and a fixed scale), `day`, `instant`, `tag`, `yes_no`; whole numbers up to 2^53 − 1. No floating point: two shops must agree on 89.90. **`many: true` is this engine's own:** the specification has one value of a name for each document, so a question that filters, counts or groups by such a field runs here and cannot be sent ([VQ-113](../open-questions.md)). `search: true` also puts the value into the record's searchable text. `side: true` puts it into the second file.

### On disk: `HYBVAL01` (kinds 10 and 11 of [the store](store.md))

Header, 64 bytes: magic (8), version and flags (4), field count (4), record count (4), reserved (4), body bytes (8), checksum of the documents file it belongs to (8), SHA-256 of the declaration cut to 16, checksum XXH3-64 (8). Then a table, 40 bytes a field: id u16, type u8, flags u8, width u8 + 3 reserved, offsets of its parts (4 × u64). Then each field's parts:

| Type | Parts | Bytes a record |
| --- | --- | --- |
| whole numbers, dates, decimals | bit map "has a value"; smallest value i64; differences in 1, 2, 4 or 8 bytes, the least that fits | 0.125 + 1 to 8 |
| yes/no | two bit maps | 0.25 |
| tag, one a record | sorted words, end to end with offsets; the word's number in 1, 2 or 4 bytes (0 = none) | 1 to 4 + the words once |
| tag, many | the same, and the start of each record's run, u32 | 4 + 1 to 4 for each value |

Everything is in **record order**, fixed width, so value *i* is read by one address. 100,000 items with ten fields: about 2 to 3 MB *(arithmetic)*.

**Side values** have the same form in a file of their own. A price change writes that file, the state and `MANIFEST`; the rest is kept. 100,000 prices: 0.4 MB; a million: 4 MB. **It is a new small generation, not a write in place** ([VD-56](../decisions.md)); so a reader sees all old prices or all new ones. The side values have a sequence number of their own (SPEC-DATA-12), which the answer gives, with the prices' own time if the host sent it.

**Checked at open:** header, declaration, bounds of each part, counts. **At first use of a field:** every tag number inside the word list, runs rising. Then reads need no check.

### In the plan

```
Filter   { clauses []Clause }                     all must hold
Clause   { field u16, op u8 (any_of, none_of, range, has), first u32, count u32, low i64, high i64 }    32 bytes
OrderKey { field u16, direction u8, missing u8 (last) }                                                   4 bytes
Facet    { field u16, most u16 (first value 100), own_filter u8 (counts, left_out), counted u8, adds_up u8, ranges []Range }
Cap      { field u16, per_group u8 }
```

The operations of a message (`is`, `in`, `not_in`, `below`, `above`, `at_most`, `at_least`, `exists`) become these four at the door. **The ninth, `starts_with` ([SPEC-PLAN-25](../spec/04-plan.md)), is `range` on the sorted words of a tag:** words sort by their bytes, so all that begin with a text lie side by side, and the leaf finds the first and the last by two searches (`low`, `high` are then numbers of words, end not included). No word begins so: nothing matches. For another type than `tag`, and for an empty text, it is refused by name. For files, `starts_with` on `path` is the path prefix that `scope` has today. Two field numbers are kept for files: `0xFF01` time of change, `0xFF02` first date found, both from the profile section. So files sort by date without a values file. In a declaration they are two ordinary values, `modified` (`instant`) and `first_date` (`day`).

Limits are the specification's: 32 filters of at most 256 values, 8 order entries, 16 facets of at most 1,000 values or 100 ranges. A field that the index does not have, or an operation its type does not know: refused by name (VD-17), never ignored. Tags in a plan are words; each leaf looks them up once in its sorted list. A tag it does not hold matches nothing.

### The walk

For each match, after rights and before the top:

1. Test each clause. Count how many fail and remember one that failed.
2. **None failed:** the record is a result. Offer it to the top; add 1 in every facet.
3. **All that failed are on one field, and a facet of that field has the mark `own_filter: left_out`:** add 1 in *that* facet only. So it ignores its own filter, in one walk. (A price between two ends is two filters on one field; so it is the field that counts, not the number of filters that failed.)
4. Otherwise go on.

**The mark is the specification's** ([SPEC-PLAN-23](../spec/04-plan.md)). Its default counts under every filter. A shop's host asks for `left_out` on each facet beside which a person can tick, as shops show it; the page of choices then stays whole after the first tick.

**Ranges** are the plan's ([SPEC-PLAN-24](../spec/04-plan.md)): from, and below. They are counted in an array of their own, one number a range, and all are listed.

A question without words (a category page) walks all records instead of lists; score 0; order by the order keys.

**Facet counts** are kept in one `u32` array over the field's words: 10,000 brands are 40 KB. Above 65,536 words: a table by hash of those met. The answer gives the first `most` by count, ties by word, and `others_at_most`, the most any value not listed can have. On one index the counts are exact. In a join every value carries the least and the most it can be, by SPEC-MERGE-15; a host that wants tight counts from many parts asks for a larger `most`, up to 1,000, and shows fewer. Whether counts of several parts may simply be added is `adds_up`, which the *plan* says: true for counts of documents in parts that share none, false for groups that may lie in two.

**With a cap:** the count is of **groups** if the facet says `counted: groups`: a bit for each (value, group) already counted. That needs memory for each pair met and is bounded by `question_bytes`; over it, the question is refused as `too_expensive`: a count of another kind than the plan asked for would be another answer.

### The top with a cap

The leaf keeps k results with at most *c* of a group. When a new one comes:

- its group already has *c* in the top: it replaces the group's worst if it is better, else it goes;
- otherwise, as today: enters if better than the overall worst.

A map from group to its members in the top, at most k entries, goes beside the heap.

**Why one pass is enough, and why parts join exactly.** "At most *c* of a group and at most k in all" is a structure mathematicians call a *matroid*. For those, keeping the best allowed set and exchanging on each arrival gives the true best set at the end; and the best set of a union is found within the union of the parts' best sets. That is the [merging rule](../distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact), with its reason.

**What the first version has: one cap** ([SPEC-PLAN-17](../spec/04-plan.md)). What follows on nested caps holds **if [VD-55](../decisions.md) is yes**, and the specification then gains them with vectors of their own.

**It also says more than the vision's draft.** *Nested* caps (one per variant inside two per seller) are such a structure too. So they could be applied in the tree. *Crossing* caps (variant, and equal content) are not, which is why the independent reader could break them; they stay with the asker, as VD-24 says. This is a known theorem applied, not a test: step D5 must still run it against a plain sort.

### Sorting beside relevance

- **By a value:** order entries first, then score, then key. Missing last, whichever way the entry runs.
- **By relevance with the shop's figure:** `score_step` s: compare the whole part of the quotient `score / s`, rounded to `f32` first (SPEC-SCORE-10), then the figure, then the exact score. `s` is a number in the plan. The planner sets it as a share of the question's **largest possible score** (the sum over groups of weight × (k1 + 1)), first value 1/20. A step fixed in points would be coarse for one-word questions and fine for long ones. The share is to be measured (VQ-25). **It is this planner's own rule:** the specification knows only the number in the plan, and a leaf never sees the share.
- The reasons of a result show step, figure and score.

### Words

- **Synonyms:** a file the host gives at open or with a question: `{"version": "2026-12-01", "rules": [{"from": ["sneaker"], "to": ["trainer"], "both": true, "weight": 0.8}]}`; at most 10,000 rules. The planner adds members with reason `synonym`. The version is in the plan and the answer. Several words on a side are not in the first version.
- **Misspelling, `fuzzy-v2`** (planner only, chosen by name, off for files): also when the word *is* held. A near word at distance 1 joins the group with weight 0.5 if its frequency is at least 20 times the typed word's *(first value)*, both at least 5 letters, neither with digits. The typed word keeps weight 1. The answer says so. Trap: rare true names beside common words. A test set of both kinds comes first (VQ-14).
- **Placed results:** a list of keys to pin or to hide, applied by the asker at the end, each marked `placed: true`. Not in scoring.

### Reload beside the live index

Build into a new folder, then the host opens it and closes the old one. The engine already allows it; what is added is a line of documentation and a test.

## What it costs, and what it should give

| What | Figure | Kind |
| --- | --- | --- |
| nDCG@10 on WANDS | The declared title and one passage a product: the trial's 0.6866 was on 47 of 480 questions | Measured, small |
| One filter test | 1 to 3 ns when the value is in the processor's cache; 100,000 matches × 3 filters × 5 facets: about 2 to 5 ms | Guess |
| p95, 100,000 items, 3 filters, 5 facets | target under 50 ms | Target of the roadmap |
| Disk | 2 to 3 MB for 100,000 items with ten fields | Arithmetic |
| Library | +40 to 70 KB (2.1 MB today) | Guess |
| A file index | one pointer that is null | Design |

**Bounds** ([store](store.md)) are not needed here: facets must visit every match. They start only if questions *without* facets on a million items stay over 50 ms after all of the above.

## What could go wrong

[F-05, F-19](../failure-register.md) (caps and pages), F-73 (false counts), F-81 (counted twice). New: [F-93, F-94](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. Filters, facets, sort and caps against a plain walk with sorting, on 10,000 random small catalogues with ties and missing values; equal in full.
2. nDCG@10 on all 480 WANDS questions, better than phase 0 beyond its noise; no result breaks a filter.
3. p95 under 50 ms as above on the project's Mac; 100,000 and 1 million items.
4. File indexes: answers equal byte for byte, times within the timing rule, open not slower. *Stop:* the library grows by more than a third, or a phone gets slower: then values become a build option.
5. `fuzzy-v2`: on a set with 100 misspellings and 100 rare true words, more found and **no true word lost from the first three**. *Stop:* one class of true words lost.

## What it needs from the maintainer

VD-08's timing, VD-24; [VD-55 to VD-57](../decisions.md).

## Alternatives refused

- **Values inside the passage records.** Reading one price would mean reading text; and a price change would rewrite it.
- **Lists of records for each value** (as words have). Best for rare values alone; the walk looks at each match anyway. May come as `derived` when questions without words on a million items need it.
- **Floating point values.** 0.1 + 0.2.
- **A mixing formula in version 1.** The steps give a shop what it needs first, and one can explain them.
- **Weights for each text field** (brand above description). Needs lengths and counts for each field. The trial's result came without. Written down as [VQ-207](../open-questions.md).

## Weakest point, by its author

Speeds are guessed throughout. And the step as "a share of the largest possible score" is my own rule: it is even across question lengths, but a question with one rare word may get steps so wide that the shop's figure rules the page.
