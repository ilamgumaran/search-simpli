# The draft specification

**Status: Proposed.** Part of the [draft vision](../README.md). **Nothing here binds a build, and nothing is approved.** Suite and protocol 0.3 ([what changed](vectors/README.md#changes)).

Many devices, each with its own documents and perhaps its own program, are to answer one question together, correctly, and say what they could not reach. This folder writes down what they must agree on. It is the long form of the [outline](../specification-outline.md).

Begin with [part 1](01-scope-and-conformance.md); it needs no knowledge of search engines. The first paragraph of every other part doesn't either.

| Part | Says | Rules |
| --- | --- | ---: |
| [1. Scope, terms and levels of conformance](01-scope-and-conformance.md) `SPEC-SCOPE` | What this is about, the words used, who must do what | 8 |
| [2. The data model](02-data-model.md) `SPEC-DATA` | Documents, passages, partitions, owners, values, identity | 18 |
| [3. Text analysis](03-text.md) `SPEC-TEXT` | How text becomes words | 8 |
| [4. The plan](04-plan.md) `SPEC-PLAN` | The question with its weights, complete | 25 |
| [5. Scoring: bm25-w1](05-scoring.md) `SPEC-SCORE` | The score, to the last bit | 16 |
| [6. The answer](06-answer.md) `SPEC-ANSWER` | The list, the report on what was searched, and what a reader checks | 20 |
| [7. Merging](07-merging.md) `SPEC-MERGE` | Many lists into one, in any tree; pages | 18 |
| [8. Messages](08-messages.md) `SPEC-MSG` | Every message, refusals, time | 21 |
| [9. Rights, ownership and freshness](09-rights-ownership-freshness.md) `SPEC-RIGHTS` | Who may see, who may write, how old | 19 |
| [10. Hardware](10-hardware.md) `SPEC-HW` | Faster ways that change nothing | 6 |
| [11. Versions and change](11-versions.md) `SPEC-VERS` | How all this may change | 7 |
| [12. What this specification leaves free](12-left-free.md) `SPEC-FREE` | What everyone may do as they like | 3 |
| [13. How documents are cut into passages](13-passages.md) `SPEC-PASS` | Lines, windows, headings, fences: the two cutters of today | 12 |
| | | **181** |

| Beside them | |
| --- | --- |
| [`schemas/`](schemas/) | 16 messages and the declaration of a collection, as JSON Schema |
| [`vectors/`](vectors/README.md) | 516 inputs with their one right output |
| [`reference/`](reference/) | `model.py`, the first reader of the vectors; `doors.py`, which counts where bits can part |
| [Conformance of today](conformance-of-today.md) | What `search-simpli` 0.13.24 does, does otherwise and lacks |
| [Decisions](../decisions.md#asked-by-the-specification) | VD-30 to VD-40, for the maintainer. **VD-37 first**: a principle and the rule of no trace meet |
| [Open questions](../open-questions.md#questions-of-the-specification) | VQ-101 to VQ-121 |
| [Test plan](../test-plan/by-rule.md) | For every rule, how the *engine* would be tested against it |

## Running it

```sh
python3 -m unittest tests.test_vision_spec_vectors    # every vector, schema and rule; some twelve seconds
python3 docs/vision/spec/reference/doors.py           # where bits can part; some six seconds
```

## What this proves, and what it does not

**One author wrote the text, the vectors, the model and the test. That they agree shows that they agree, not that any of them is right.** Four things soften it. Scores were made a second time with exact fractions, by code that shares no arithmetic with the model. Merging is compared with one plain sort written separately. And the order was compared with today's Python reference, which is not this author's. One word's part of a score was computed once in Zig and in JavaScript with the same bits.
None of it replaces a second builder in another language who has only the text. Nothing here ran on a network, and nothing on a second kind of processor.

## What it rests on

The text assumes the recommendations of the vision's [decisions](../decisions.md), of which the maintainer has taken none. A rule that rests on one says `(assumes VD-nn as recommended)`, and each part ends with what would change.
