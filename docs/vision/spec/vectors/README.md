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
| `cut` | `key` and `text` of a document under `folder-v1`; perhaps `report`: `text` | its passages: first line, last line, number of characters, and the text if asked |
| `canonical` | `json`, a text | the canonical form and its SHA-256 |
| `plan_id` | `plan` | its id |
| `tree` | `plan`; `partitions` with their documents already cut and counted; `trees`, nested lists of partition names; perhaps `labels` the asker holds; `silent`: parts that do not answer, with their state and bound; `report`: what else to show | the hits `[key, passage, partition, bits]`, the reasons for not exact, that all trees agree, and what `report` asked |
| `pages` | `plan`, `partitions`, `tree`, how many `pages`; perhaps `later_partitions`, which take their place from page two on | the hits and reasons of each page |
| `askers` | `plan`, `partitions`, `tree`; `askers`, a list of sets of labels | for each: the hits, `undisclosed`, the documents known, the digest |
| `fetch` | `partitions` whose passages have a `text`, or `null` where none is kept; the `labels` held now; `hits` and `bytes_at_most` as in the message | what is sent, and what is not with the reason |
| `cover` | what each child was given and what it answered for | refused or not |
| `unlike` | two honest leaves, and what is changed in one | hits and reasons |
| `fresh` | what the asker demands, the row of a copy | `answered` or `too_old` |
| `state` | code of a refusal | how the parent counts it |
| `plan`, `message` | the plan or message (`message`, `text`, `bytes` in hexadecimal, or `spaces` put before it), perhaps what the instance `can`, and `now` | the code of the refusal, or `null` |

In `partitions` a document's `values` may hold any value; those in `side` are side values, whose differences make two results (SPEC-DATA-17). A partition's `label_list` is what its owner declared (SPEC-RIGHTS-18); left out, nothing is declared.

`two_caps_inside` in V-TREE-012 shows the *wrong* answer of a tree that applies both caps itself. It is there to be avoided.

In the state `skipped` the vectors say that a part was left out, not that leaving it out was right: how a card shows that has no vector yet.

## How they were made

Expected scores and bounds come from exact fractions, rounded in whole numbers. Hashes and canonical forms were written by hand, or hashed from a form written by hand. Hits of most trees come from one plain sort of everything; those of small ones, the refusals and the pages were written by hand. In each case the model was then run and had to agree. **Coverage, counts and `plan_id` were taken from the model** and looked through by the author:
here the vector proves least. Random trees are recorded, so a run needs no random numbers.

## Changes

**0.3, 23 December 2026** (S8-T6), after the [second reading](../../reviews/2026-12-23-second-reading-spec-and-design.md):

- **66 new vectors:** V-TREE-042 to V-TREE-053, V-ASK-001 to V-ASK-004, V-FETCH-001 to V-FETCH-004, V-MSG-058 to V-MSG-075, V-PLAN-062 to V-PLAN-072, V-CUT-001 to V-CUT-017; three new kinds, `askers`, `fetch` and `cut`. All expected values were written by hand, but for the four digests, and the model agreed at the first run, as did today's Python reference for the kind `cut`, which the model does not know.
- **New fields, so other inputs in old vectors:** a hit and a cursor's place carry `side`; a facet says `over`; a right says `allows`, and its `plan_id` may be `null`; a filter may ask `starts_with`; a declared field may be `once`; `fetch` names its `collection`; `changed` has `label_list`. The partitions of the vectors that show coverage declare an empty `label_list`, but V-TREE-023, which declares none. No `plan_id` moved.
- **One expected value changed:** V-TREE-023 now expects `undisclosed: possible`, by the corrected SPEC-ANSWER-16. Facets in expected answers gained `over`. No other expected score, order, count or refusal changed.
- The protocol is 0.3 in every message, and 0.4 is the later one in V-MSG-029.
- **Added the same day** (S8-T7, after the [third reading](../../reviews/2026-12-23-third-reading-corrections-and-retention.md)), before any 0.3 was approved or left its branch, so the number stays: V-MSG-076 to V-MSG-081. A message without a right is now refused unless the instance says `anyone_may_ask`, a new field of its card and of `can`; `rights_needed` is gone. So the inputs of V-MSG-003, 004, 007, 011, 013, 068 and 072 to 074 say or drop it. **No expected value changed.**

**0.2, 23 December 2026** (S8-T4), when the specification and the [design](../../design/README.md) were made one:

- **23 new vectors:** V-PLAN-050 to V-PLAN-061, V-TREE-036 to V-TREE-041, V-PID-004 to V-PID-006, V-MSG-056 and V-MSG-057, for `not_in`, the mark `own_filter`, `ranges`, and vectors in binary32.
- **The `plan_id` inside 17 vectors:** V-MSG-001, V-MSG-033 to V-MSG-043, V-MSG-054, V-MSG-055, V-PLAN-045, V-PLAN-047 and V-PLAN-048. Their plans have facets or a vector, whose new fields have defaults, and an id is taken with every default written out (SPEC-PLAN-03). **What these vectors expect did not change.**
- **The protocol is 0.2** in every message, and 0.3 is now the later one in V-MSG-029. Declarations name `vector_form`.
- No expected score, order, count or refusal of suite 0.1 was changed.

A wrong vector is a fault like any other. Say which, and why; it is changed only with a new version of the suite (SPEC-VERS-04).
