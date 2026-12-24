# The specification, in outline

**The full draft, with numbered rules and test vectors that run, is in [`spec/`](spec/README.md).** This page stays as the short form; where the two differ, the draft says why.

**Status: Proposed.** Part of the [draft vision](README.md). An outline: names, numbers and encodings here are placeholders until each part is written, tested and approved. Nothing binds a build.

**Aim.** Someone who has never seen our code, on a device and in a language of their choice, can build an instance that joins others, and can **prove** it by running a suite. MUST, SHOULD and MAY are
used in their usual technical sense.

## 1. What it fixes, and what it leaves free

| Fixed | Free |
| --- | --- |
| How text becomes words (analyser versions) | How the index is stored on disk |
| What a plan means | How it is run: lists, scans, threads, kernels |
| The score, bit for bit | Any pruning that does not change it |
| The order, and the rules of merging | The shape of the tree; who merges |
| Messages and their versions | The transport |
| Origin and coverage | Pictures, wording, interfaces |
| What must be refused | Whether to answer at all |

**The files on disk are not part of the network's specification.** An implementation may keep its own. A **second, optional** profile fixes our segment format, for those who want to exchange segments as copies. Without it, copies are
exchanged as documents and indexed again.

## 2. Levels of conformance

| Level | Can | Needs |
| --- | --- | --- |
| **L0 Engine** | Run a plan over its own data, answer with origin and coverage | Parts 3 to 6 |
| **L1 Leaf** | Do that for others | + part 7 messages, versions, refusals |
| **L2 Merger** | Join answers of others | + part 8 |
| **L3 Router** | Read and write cards, choose whom to ask | + cards |
| **L4 Copies** | Hold replicas | + ownership, segments or documents |
| Options | `vectors`, `facets`, `values`, `sound-keys`, `signed`, `segments-v1` | Each its own tests |

A phone app may be L1 for its owner's circle. A shop's server is L4. A claim names level, options and the suite's version: "L2, facets, suite 1.3".

## 3. Data model

```text
Realm        id, authority key, policy version
Instance     id = public key, label, card, membership (signed, with an end date)
Collection   id, declared fields: name, type, analyser, may it be searched / filtered / counted / sorted
Partition    id, collection, owner, term, sequence
Document     key (stable, chosen by the source), kind = file | record,
             fields, rights labels, content hash, keep-until?, group key?
Passage      document key, field, from–to in bytes and lines, section, text
Value        text | whole number (64 bit) | decimal (whole number and scale) | date | tag | yes/no
Side value   document key, name, value, own sequence
```

- **Decimals are not floats.** A price of 19.99 is 1999 with scale 2.
- A **key** never changes while the document is the same thing. It is not a path that may be private: it may be a keyed hash of one, with the path given only to those who may see it.
- Dates have a zone, or are marked as having none.

## 4. The plan

```json
{ "protocol": "0.1", "plan_id": "…", "scoring": "bm25-w1", "analyzer": "unicode61-v3-like",
  "collection": "boots", "k": 50, "after": null,
  "must": [ {"group": [ {"field": "title", "term": "boot",  "weight": 7.25},
                        {"field": "body",  "term": "boot",  "weight": 3.5} ]} ],
  "should": [ {"group": [ {"field": "body", "term": "waterproof", "weight": 5.75} ]} ],
  "filter": [ {"value": "price", "below": [10000, 2]}, {"value": "in_stock", "is": true} ],
  "field_norms": {"title": {"average": 6.5, "b": 0.5}, "body": {"average": 210.0, "b": 0.75}},
  "k1": 1.2, "order": ["score_step", "margin_rank:asc", "score", "key", "partition"], "score_step": 2.0,
  "group_cap": {"by": "variant_of", "most": 1}, "cap_at_asker": {"by": "hash", "most": 1, "over": 100},
  "facets": [ {"value": "brand", "most": 20} ],
  "counts_version": "…", "counts_age_seconds": 3600, "depth_left": 4, "features_needed": ["values", "facets"],
  "rights": "…signed, for this plan_id, short-lived…", "time_ms": 120, "need": "any", "reach": "routed" }
```

(Invented. The present analyser's true identity will be used.) Rules:

- The plan is **final**: no leaf adds, drops or changes a word.
- Weights are 32-bit floats. In a text encoding they are written so that the same bits come back; in a binary one, as bits.
- **`features_needed`**: anything not known means refusal of the whole plan. Fields an instance does not know that are *not* listed there may be passed on untouched and ignored. This is how the protocol can grow.
- `plan_id` is a hash of the plan without time, rights and depth left. Answers repeat it, with the counts' version and age. **Same plan, same data, same answer.** The same words from two askers may be two plans.
- **`order` belongs to the plan and is applied at every level**, never only at the asker. `score_step` cuts the score into coarse steps (the largest whole number not above score ÷ step), so that a shop's figure can decide inside one.
- One `group_cap` is applied in the tree. `cap_at_asker` comes after the merge, over a longer list, by definition ([distributed search, section 4](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact)).
- `after` holds the place, the sequence digest, and the groups already shown with their counts.
- `reach` is `routed`, `all` or `wide`. A wide question needs a right that names it.
- Every part has a limit: words, groups, filters, k, bytes.

## 5. Scoring, version `bm25-w1`

For each group, in the plan's order, take its **best** word (largest contribution), then add the groups up, in order, starting from 0. The contribution of one word in one field:

```text
norm  = 1 − b + b × length / average
part  = weight × (tf × (k1 + 1)) / (tf + k1 × norm)
```

- 32-bit IEEE 754, nearest, ties to even; each operation rounded; **from left to right as the full specification writes it out**; no fusing.
- `length` is the number of words the analyser gives. Not a compressed approximation.
- **Whole numbers above 2^24** do not fit a 32-bit float exactly. A count or length becomes one by rounding to nearest, ties to even, in one step.
- **The final sum is taken in the plan's order**, even when an implementation read the words in another order in order to skip.
- **Upper bounds used for skipping are rounded up.** A bound a hair too low drops a right result.
- No logarithm, no exponent, no root. Not a number or infinite anywhere: refuse the plan.
- How the *planner* gets weights is **recommended, not fixed** (inverse document frequency as today). Two planners may weigh differently; one plan gives one ranking.

This is close to today's `scoring.zig`, which computes rarity inside. The folding groups are close to this form too: they take the best member and never the sum. **The title rule `title-field-v1` does not fit.** It multiplies a file's title score by the share of the question's words found in the
title, a product over the whole question, which no sum of weights can give. Either the plan gets a title part with that share in it, or the rule is replaced ([VD-22](decisions.md#vd-22-what-becomes-of-the-title-rule)).

**Vectors**, as an option: 8-bit whole numbers, exact dot product in whole numbers, model identity must match, else refuse.

## 6. The answer

```json
{ "plan_id": "…", "from": "…instance…",
  "lists": [ {"channel": "words", "merge": "score", "exact": true, "hits": [
     {"key": "…", "p": 0, "score": 14.375, "order_values": [3], "group": "…", "hash": "…",
      "lengths": [9, 212], "counts": [[1, 0], [3, 2]]} ],
     "best_not_sent": 0.0 } ],
  "partitions": [ {"partition": "shoes-12", "owner": "…", "served_by": "…", "term": 4, "sequence": 90217} ],
  "counts_version": "…", "counts_age_seconds": 3600,
  "facets": [ {"value": "brand", "counted": "variants", "counts": [["Northpath", 120]], "error_at_most": 0} ],
  "coverage": { "…": "see distributed search, section 8" } }
```

- **Identities stand once**, in `partitions`; a hit names its partition by number (`p`). A hit then takes about 150 bytes in JSON and 70 in binary, against about 400 and 200 with all of it repeated. A merger renumbers `p` and changes nothing else.
- `lengths` and `counts`, per field and per word of the plan, let the asker recompute the score.
- Text comes by a second message, `fetch`, with keys, places and a byte budget. It brings the leaf's **signature** over the hit, its partition's line, the text and `plan_id`. A fetch checks rights again.

## 7. Messages

| Message | Answer | Notes |
| --- | --- | --- |
| `hello` | card: levels, options, versions, limits | Once per connection |
| `words` | per word: documents, near words | For the planner, where rights allow |
| `search` | answer | Only this one is needed for L1, with `hello` and `fetch` |
| `fetch` | passages | |
| `cancel` | none | Best effort |
| `card` | partition cards | L3 |
| `segments`, `segment` | list, bytes | L4 |
| `erase`, `erased` | confirmation | L4 |

**Encoding.** First JSON, in the way the present [contracts](../../contracts/) are written, because people can read it. A binary form only after a measurement shows need. Both say the same.
**Refusals** are a fixed list: `busy`, `no_retry_busy`, `not_allowed`, `cannot_run_plan`, `too_expensive`, `no_time`, `too_old`, `unknown_partition`, `invalid`.
**Transport**: anything that carries bytes in order, proves both ends and encrypts. HTTP over TLS is the first.
For a model's host, [MCP](../mcp-server.md) stays the front door. It is not used between instances: it is made for tools and consent, not for merging.

## 8. Rules a merge must obey

1. **Total order**: score high to low, then the plan's order values, then key, then partition. All of it by bits and bytes, no language-dependent sorting.
2. **At most k** hits per list, the first k in the order, after doubles and group caps.
3. **Nothing changed** in a hit, except the number that points into `partitions`.
4. **One answer per partition, one path per partition.** A parent names what each child covers; the sets do not overlap; a child never widens its own. Copies are asked only by the same parent. `depth_left` falls by one at each level, and at 0 no one is asked.
5. **Lists stay apart** by channel and class.
6. **Coverage adds up.** Known = answered + skipped + not asked + too old + late + unreachable + refused + mismatch. What may not be disclosed is outside "known". A silent child is counted by its parent.
7. **`exact`** is true only if every child's list is, none was cut below k, and a cap at the asker left at least k.
8. **`best_not_sent`** is the largest of the children's and its own.
9. **Any grouping, any order of arrival, any repetition** gives the same list (associative, commutative, idempotent).
10. A merger that is late **sends what it has**. It never waits for perfection and never pretends.

Rule 9 is what the suite tests hardest, because it lets all else be free.

## 9. Versions

- **Protocol** `major.minor`. Same major: must understand each other, with `features_needed`. An instance speaks the present and the previous major.
- **Scoring** and **analyser** are names with their own versions. They never change under one name.
- **Collection fields** have a version. A leaf with an old one refuses filters it does not have.
- **Suite** has its own. Old suites stay available.
- A version ends with a date, announced a year before (first value). Phones update slowly.

## 10. The conformance suite

Files and a small runner, **no code of ours needed**: input, expected output, in JSON and bytes. The runner speaks to an implementation through one narrow door: a program that reads messages on standard input and writes them on
standard output, as `searchd serve` does today ([service](../zig-rpc-service.md)).

| Part | Contents | Passed when |
| --- | --- | --- |
| **S1 Words** | Texts in many scripts and the words they give | Equal |
| **S2 Scores** | Numbers in, bits out, with hard cases: counts above 2^24, bounds with and without skipping | Equal bits |
| **S3 Search** | Small collections, plans, full answers | Equal |
| **S4 Merge** | Lists and random trees from a seed; doubles, ties, one cap, empty, late. **Also:** the cap at the asker, with the reader's counter-example; page two with groups shown; two parents with overlapping sets; a circle in the map | Equal to one global sort; or refused; or marked not exact where it is not |
| **S5 Coverage** | Trees with silent, refusing, late, old children | The sum holds, the reasons are right |
| **S6 Refusal** | Unknown features, too large, no right, damaged | Refused, right reason, no crash |
| **S7 Rights** | Each question with and without hidden documents | **Not one byte differs** |
| **S8 One against many** | One collection as one index, and cut into 2, 7 and 50 parts | Equal in class A |
| **S9 Versions** | Mixed pairs | As the table says |
| **S10 Hostile** | Wrong scores, forged origin, broken signature, repeated ids | Found, dropped, reported |

Speed is not part of it. A slow implementation can be right.

**Truth comes from** the Python reference in this repository, as today for the engine's goldens. **A suite made by the code it tests proves little**, so expected values are made by the reference, checked by the Zig engine, and **S2 and S4 by a
third small implementation in another language** before version 1.0. Vectors have a hash. A change of an expected value is a new version, never a repair in silence.

**Claiming conformance** is by publishing the runner's report. The project keeps a list and gives no seal.

## 11. Form and licence

A folder of its own, `spec/`, readable without the engine; text and vectors under the repository's MIT licence unless the maintainer decides otherwise ([VD-10](decisions.md)). Every rule has a number, and every number a test or the
word "untested". Order of writing: parts 5, 6, 8 with S2, S4, S5 first (phase 3), then the rest as phases need them. **Not one large document in advance.** A specification without running code on two sides is a guess.
