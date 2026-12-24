# Test vectors

**Status: Proposed.** Part of the [draft specification](../README.md). Suite 0.3.

A vector is a question with its one right answer. An implementation in any language can read these files, feed each input to its own code and compare. **Compare exactly**: a score that differs in the last bit has failed.

## Form

Each file is one JSON object: `form` (1), `suite`, `part`, `status`, and `vectors`. Each vector has exactly six fields:

| Field | |
| --- | --- |
| `id` | Never used twice, such as `V-TREE-012` |
| `kind` | What to do with the input; below |
| `rules` | The rules it tests |
| `about` | What to see in it, in a sentence |
| `input`, `expected` | By kind |

**Numbers.** Where bits matter, a binary32 number is given as its eight hexadecimal digits: `40e80000` is 7.25. In plans and messages numbers stand as SPEC-MSG-06 asks.

| Kind | Input | Expected |
| --- | --- | --- |
| `number` | `decimal`, text as it stands in JSON; or `count` | whether it is a binary32 number, and its bits |
| `contribution` | `weight`, `average`, `b`, `k1` as bits; `count`, `length` | bits of the part (SPEC-SCORE-06) |
| `score` | `plan`, `evidence` as in a hit | bits of the score |
| `recompute` | the same and a `claimed` score | does it agree |
| `step` | `score`, `width` as bits | the coarse step |
| `bound` | `plan` | bits of its bound |
| `words` | `text` | the words of `analyzer-v2` |
| `cut` | `key` and `text` of a document under `folder-v1`; perhaps its `name`, where the key is made and not the name, or the `cut_as` its owner declares; perhaps `report`: `text` | its passages: first line, last line, number of characters, and the text if asked |
| `canonical` | `json`, a text | the canonical form and its SHA-256, or `refused` |
| `plan_id` | `plan` | its id |
| `tree` | `plan`; `partitions` with their documents already cut and counted; `trees`, nested lists of partition names; perhaps `labels` the asker holds; `silent`: parts that do not answer, with their state and bound; `report`: what else to show | the hits `[key, passage, partition, bits]`, the reasons for not exact, that all trees agree, and what `report` asked |
| `pages` | `plan`, `partitions`, `tree`, how many `pages` at most, fewer when a page that read no hit ends the list; perhaps `later_partitions`, which take their place from page two on | the hits and reasons of each page |
| `askers` | `plan`, `partitions`, `tree`; `askers`, a list of sets of labels | for each: the hits, `undisclosed`, the documents known, the digest |
| `fetch` | `partitions` whose passages have a `text`, or `null` where none is kept; the `labels` held now; `hits` and `bytes_at_most` as in the message | what is sent, and what is not with the reason |
| `cover` | what each child was given and what it answered for | refused or not |
| `children` | `plan`, `fresh`; for each child in `covers` the partitions it was given, and in `answers` what it sent: a message, a text, or `null` for silence; perhaps `id`, that of the question, which each answer's must then be; perhaps `report`: `why_not_exact` | for each child the state its partitions got, or `null` where its answer was taken; the hits, how many partitions in each state, the missing ones, whether they could have changed the list, and what `report` asked |
| `beat` | `plan`, `partitions` under one merger, and in `beats` several values of `beat` | is it one `data_digest`, and the hits for each value |
| `erase` | the `keys` to erase; those `kept` by law; the keys in the `current` generation, in each `retained` one and in each held by an open handle | `done`, `kept`, `pending`, as in `erased` |
| `unlike` | two honest leaves, and what is changed in one | hits and reasons |
| `fresh` | what the asker demands, the row of a copy, whose age may be `null` | `answered` or `too_old` |
| `state` | code of a refusal | how the parent counts it |
| `plan`, `message` | the plan or message (`message`, `text`, `bytes` in hexadecimal, or `spaces` put before it), perhaps what the instance `can`, and `now` | the code of the refusal, or `null` |

A `canonical` text that no receiver reads expects `refused`, with the code, in place of the form.

Of the kind `children`: V-CHILD-029 holds for every receiver, since the bound is list B's and needs no counting. V-CHILD-028, 030 and 031 show a receiver that recomputes, which is an asker that follows the SHOULD of SPEC-ANSWER-07 or a merger that chooses to. A merger that does not recompute passes such a hit on as it came, keeps every MUST, and is not measured by those three.

In `partitions` a document's `values` may hold any value; those in `side` are side values, whose differences make two results (SPEC-DATA-17). A partition's `label_list` is what its owner declared (SPEC-RIGHTS-18); left out, nothing is declared.

`two_caps_inside` in V-TREE-012 shows the *wrong* answer of a tree that applies both caps itself. It is there to be avoided.

In the state `skipped` the vectors say that a part was left out, not that leaving it out was right: how a card shows that has no vector yet.

## What a schema alone lets through

These plans and messages pass their JSON Schema in any validator, and this specification refuses them as `invalid`. Whoever checks with a schema and nothing else fails here. `test_the_list_of_what_a_schema_lets_through_is_whole` holds the list to the vectors.

| | Rule |
| --- | --- |
| V-PLAN-016, V-MSG-052, V-MSG-057: not exactly a binary32 number | SPEC-MSG-06 |
| V-PLAN-012, V-PLAN-017, V-PLAN-018, V-PLAN-021, V-PLAN-022, V-PLAN-026, V-PLAN-028, V-PLAN-030, V-PLAN-059, V-PLAN-060: words, norms, title and vector that do not fit each other, or numbers too small | SPEC-PLAN-10 to 13, SPEC-SCORE-05, 13, 16 |
| V-PLAN-034, V-PLAN-051, V-PLAN-070 to V-PLAN-072: a filter's operator and its value | SPEC-PLAN-14, 25 |
| V-PLAN-037, V-PLAN-039, V-PLAN-083 to V-PLAN-086: the order | SPEC-PLAN-15 |
| V-PLAN-043, V-PLAN-053 to V-PLAN-055: `show`, and ranges | SPEC-PLAN-18, 24 |
| V-PLAN-046 to V-PLAN-048, V-PLAN-063 to V-PLAN-066, V-PLAN-076, V-PLAN-079, V-PLAN-080, V-PLAN-082, V-MSG-104 to V-MSG-106: a cursor | SPEC-PLAN-21 |
| V-MSG-033, V-MSG-035: `plan_id`, and the cover | SPEC-PLAN-03, SPEC-MERGE-08 |
| V-MSG-044 to V-MSG-049, V-MSG-053, V-MSG-075, V-MSG-087 to V-MSG-101, V-MSG-108: an answer that contradicts itself | SPEC-ANSWER-19 |
| V-MSG-112: one document with two fates | SPEC-RIGHTS-14 |
| V-MSG-114: a `cannot_speak` that names no protocol; a parent counts such a child as `invalid`, where it counted `mismatch` before, since what was sent is broken | SPEC-MSG-09 |

Left out are the vectors given as `text`, `bytes` or `spaces`, whose fault lies in the JSON before any schema sees it, and those of the kind `children`, which need the question.

## How they were made

Expected scores and bounds come from exact fractions, rounded in whole numbers. Hashes and canonical forms were written by hand, or hashed from a form written by hand. Hits of most trees come from one plain sort of everything; those of small ones, the refusals and the pages were written by hand. In each case the model was then run and had to agree. **Coverage, counts and `plan_id` were taken from the model** and looked through by the author:
here the vector proves least. Random trees are recorded, so a run needs no random numbers.

## Changes

**0.3, 24 December 2026** (S9-T9), before any 0.3 was approved, so the number stays:

- **1 new vector:** V-MSG-120, a `protocol` written with Arabic-Indic digits: `invalid`, since a version's digits are those of ASCII. The model, which read the digits of any script and answered `cannot_speak`, takes ASCII only since this task.
- **No input and no expected value of an old vector changed.**

**0.3, 24 December 2026** (S9-T8), before any 0.3 was approved, so the number stays:

- **1 new vector:** V-CUT-060, a name whose ending `.markdown` is written with the Kelvin sign: plain text. The Python reference cuts it so since S9-T5; the model, which folded the ending by Unicode, since this task.
- **No input and no expected value of an old vector changed.**

**0.3, 24 December 2026** (S8-T11), after the [third outside reading](../../reviews/2026-12-24-durable-evolution-contract.md), before any 0.3 was approved, so the number stays:

- **6 new vectors:** V-MSG-114 to V-MSG-119. A receiver now refuses as `invalid` a `cannot_speak` that names no protocol, and an entry of `protocols` that has not the form of `protocol`.
- **No input and no expected value of an old vector changed.**

**0.3, 24 December 2026** (S8-T10), after the [second outside reading](../../reviews/2026-12-24-research-design-extension.md), before any 0.3 was approved, so the number stays:

- **18 new vectors:** V-CHILD-019 to V-CHILD-032 and V-CAN-009 to V-CAN-012. A `children` input may have `id` and `report`; a `canonical` vector may expect `refused`. `why_not_exact` gains `score_refused` (a working assumption).
- **One old vector has a longer `about`:** V-TREE-015. **No input and no expected value of an old vector changed.**

**0.3, 23 December 2026** (S8-T6), after the [second reading](../../reviews/2026-12-23-second-reading-spec-and-design.md):

- **66 new vectors:** V-TREE-042 to V-TREE-053, V-ASK-001 to V-ASK-004, V-FETCH-001 to V-FETCH-004, V-MSG-058 to V-MSG-075, V-PLAN-062 to V-PLAN-072, V-CUT-001 to V-CUT-017; three new kinds, `askers`, `fetch` and `cut`. All expected values were written by hand, but for the four digests, and the model agreed at the first run, as did today's Python reference for the kind `cut`, which the model does not know.
- **New fields, so other inputs in old vectors:** a hit and a cursor's place carry `side`; a facet says `over`; a right says `allows`, and its `plan_id` may be `null`; a filter may ask `starts_with`; a declared field may be `once`; `fetch` names its `collection`; `changed` has `label_list`. The partitions of the vectors that show coverage declare an empty `label_list`, but V-TREE-023, which declares none. No `plan_id` moved.
- **One expected value changed:** V-TREE-023 now expects `undisclosed: possible`, by the corrected SPEC-ANSWER-16. Facets in expected answers gained `over`. No other expected score, order, count or refusal changed.
- The protocol is 0.3 in every message, and 0.4 is the later one in V-MSG-029.
- **Added the same day after an outside review** (S8-T8), again before any 0.3 was approved or left its branch: 86 new vectors, V-PLAN-073 to V-PLAN-086, V-MSG-082 to V-MSG-113, V-TREE-054 to V-TREE-056, V-PAGE-006, V-PAGE-007, V-PATH-005, V-PATH-006, V-CHILD-001 to V-CHILD-018, V-BEAT-001, V-BEAT-002, V-ERASE-001 to V-ERASE-004, V-COVER-014, V-FRESH-008 to V-FRESH-010 and V-CUT-055 to V-CUT-059. Expected values were written by hand, but for the score bits of three hits in V-CHILD, taken from V-COVER-001 and the model. Three new kinds, `children`, `beat` and `erase`; `cut` may have `name` and `cut_as`; an age may be `null`.
  - *New fields, so other inputs in old vectors:* a cursor carries `labels_digest` (V-PLAN-045 to V-PLAN-048, V-PLAN-062 to V-PLAN-067), a document in `changed` carries `cut_as` (V-MSG-014), and `erased` carries `pending` (V-MSG-016).
  - *Three old vectors changed:* V-COVER-003, V-COVER-005 and V-COVER-006 gave a missing part a bound below the plan's own and called it the plan's. SPEC-ANSWER-14 now refuses that, so their bound comes from a card, in the input and in the expected report. In V-COVER-003 the word is therefore `no_as_of_cards` and not `no`; it is now the same case as V-COVER-004. **No other expected value of an old vector changed.**
  - *And 37 more for part 13,* V-CUT-018 to V-CUT-054 (S8-T5): 29 written by hand from the rules, eight taken from the two goldens.
- **Added the same day** (S8-T7, after the [third reading](../../reviews/2026-12-23-third-reading-corrections-and-retention.md)), before any 0.3 was approved or left its branch, so the number stays: V-MSG-076 to V-MSG-081. A message without a right is now refused unless the instance says `anyone_may_ask`, a new field of its card and of `can`; `rights_needed` is gone. So the inputs of V-MSG-003, 004, 007, 011, 013, 068 and 072 to 074 say or drop it. **No expected value changed.**

**0.2, 23 December 2026** (S8-T4), when the specification and the [design](../../design/README.md) were made one:

- **23 new vectors:** V-PLAN-050 to V-PLAN-061, V-TREE-036 to V-TREE-041, V-PID-004 to V-PID-006, V-MSG-056 and V-MSG-057, for `not_in`, the mark `own_filter`, `ranges`, and vectors in binary32.
- **The `plan_id` inside 17 vectors:** V-MSG-001, V-MSG-033 to V-MSG-043, V-MSG-054, V-MSG-055, V-PLAN-045, V-PLAN-047 and V-PLAN-048. Their plans have facets or a vector, whose new fields have defaults, and an id is taken with every default written out (SPEC-PLAN-03). **What these vectors expect did not change.**
- **The protocol is 0.2** in every message, and 0.3 is now the later one in V-MSG-029. Declarations name `vector_form`.
- No expected score, order, count or refusal of suite 0.1 was changed.

A wrong vector is a fault like any other. Say which, and why; it is changed only with a new version of the suite (SPEC-VERS-04).
