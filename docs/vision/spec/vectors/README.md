# Test vectors

**Status: Proposed.** Part of the [draft specification](../README.md). Suite 0.1.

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
| `canonical` | `json`, a text | the canonical form and its SHA-256 |
| `plan_id` | `plan` | its id |
| `tree` | `plan`; `partitions` with their documents already cut and counted; `trees`, nested lists of partition names; perhaps `labels` the asker holds; `silent`: parts that do not answer, with their state and bound; `report`: what else to show | the hits `[key, passage, partition, bits]`, the reasons for not exact, that all trees agree, and what `report` asked |
| `pages` | `plan`, `partitions`, `tree`, how many `pages`; perhaps `later_partitions`, which take their place from page two on | the hits and reasons of each page |
| `cover` | what each child was given and what it answered for | refused or not |
| `unlike` | two honest leaves, and what is changed in one | hits and reasons |
| `fresh` | what the asker demands, the row of a copy | `answered` or `too_old` |
| `state` | code of a refusal | how the parent counts it |
| `plan`, `message` | the plan or message (`message`, `text`, `bytes` in hexadecimal, or `spaces` put before it), perhaps what the instance `can`, and `now` | the code of the refusal, or `null` |

`two_caps_inside` in V-TREE-012 shows the *wrong* answer of a tree that applies both caps itself. It is there to be avoided.

In the state `skipped` the vectors say that a part was left out, not that leaving it out was right: how a card shows that has no vector yet.

## How they were made

Expected scores and bounds come from exact fractions, rounded in whole numbers. Hashes and canonical forms were written by hand, or hashed from a form written by hand. Hits of most trees come from one plain sort of everything; those of small ones, the refusals and the pages were written by hand. In each case the model was then run and had to agree. **Coverage, counts and `plan_id` were taken from the model** and looked through by the author:
here the vector proves least. Random trees are recorded, so a run needs no random numbers.

A wrong vector is a fault like any other. Say which, and why; it is changed only with a new version of the suite (SPEC-VERS-04).
