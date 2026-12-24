# Today's engine against this specification

**Status: Proposed.** Part of the [draft specification](README.md). `search-simpli` package 0.13.24, contracts 2.12.0, `main` at `fd01f17e`. Read on 23 December 2026 from the files named. No product code was changed, and the engine was not run for this table, except where it says so.

**In short:** today's engine is a good instance *alone*. It is no leaf, merger or asker, and was never meant to be one. What it computes is close to what a leaf must compute; what it says about an answer, and to whom, is far from it.

**Yes** = does it. **Other** = does something else in its place. **No** = has nothing for it. **n/a** = begins only with a network.

| Rules | Today | Where it shows |
| --- | --- | --- |
| **Scope** 01, 06 alone, no network | **Yes** | The engine has no network code; [`docs/architecture.md`](../../architecture.md) |
| 02 to 05 roles | **No** | One front door for a host or a model: [`zig-rpc-service.md`](../../zig-rpc-service.md), [`mcp-server.md`](../../mcp-server.md) |
| 07 refuse what one cannot do | **Other**: unknown fields are refused by closed schemas. But where the index has no vectors, `hybrid` is answered by words alone, and `vector` with an empty list; neither is a refusal. A warning says so only if the caller sent a vector: asked without one, `vector` is empty without a word | `additionalProperties: false` in [`contracts/tools/`](../../../contracts/tools/); `queryVector` and the warnings `vector_ignored` in `zig/src/ops/ops.zig`; `searchSparseTraced`, `zig/src/core/hybrid.zig` |
| **Data** 01, 02 declared collection | **No**: fields are fixed (text, title, file name) | [`title-field-v1.md`](../../title-field-v1.md) |
| 03, 04 whole document, stable key | **Yes**: root and path; a moved file is a new document | [`incremental-indexing.md`](../../incremental-indexing.md) |
| 05 private key | **No**: the path is the key and stands in every answer | `citation` in `search_knowledge.result.schema.json` |
| 06, 08, 09 content hash, two versions | **Other**: SHA-256 of a file's bytes, for integrity and for spotting change; not in ranked answers | `zig/src/core/source_v2.zig` |
| 07, 12 typed values, side values | **No** | No such field in the contracts |
| 10 named cutter ([part 13](13-passages.md)) | **Yes** in the index, **no** in a question | `chunking` in `build_index`, `src/search_platform/core.py` |
| 11, 13, 14 partitions and their changes | **Other**: whole generations with rising numbers, no term, no owner's name | [`generation-lifecycle.md`](../../generation-lifecycle.md) |
| 15 origin down to the lines | **Yes** within one instance: path, lines, section, generation. **No** owner or term | `citation`, `section_path`, `index` in the result schema |
| **Text** 03 to 07 | **Yes**, by reading, and by the model's vectors against the Python reference | `zig/src/core/analyzer_v2.zig`, `unicode_tables.zig` (13.0.0) |
| 01, 02 name and refusal | **Other**: the name is stored; there is no plan to refuse | the same |
| 08 the asker expands words | **Other**: spelling and folded forms are found inside, from the index's own words | [`fuzzy-v1.md`](../../fuzzy-v1.md), [`fold-groups-v3.md`](../../fold-groups-v3.md) |
| **Plan**, all | **No**: a question is text, `top_k` (1 to 100), `candidate_k`, roots, a path prefix, and `search_field`: `content`, `filename` or `both`. Each of the three can be written as a plan ([part 4](04-plan.md#6-the-questions-of-a-folder-of-files-written-as-plans)) | `search_knowledge.request.schema.json` |
| **Plan** 17 one hit a document | **Yes** for `both` and `filename`: one result a file. **No** for `content`: several passages of one file | `merge`, `filename_field.zig` |
| **Plan** 25 beginning of a path | **Yes**: by bytes, on root and path. Under `both` and `filename` it also changes the statistics | `matchesPath`, `hybrid.zig`; `scoreQuery`, `filename_field.zig` |
| **Scoring** 01 four operations | **Other**: rarity by `@log` inside each contribution | `zig/src/core/scoring.zig`, line 30 |
| 02, 03, 06 order, binary32 | **Yes** in Zig, once the weight is given: a copy of its expression gave the bits of the vectors ([part 5](05-scoring.md#5-the-doors-counted)). **Other** in Python: binary64, weight multiplied last | the same; `_bm25_scores` in `core.py` |
| 07, 08 best of a group, order of sums | **Yes** for groups. The sums: `both` adds in the question's order; `content` adds the grouped words after all others (`scorerTerms`, `fuzzy.zig`) | [`fold-groups-v3.md`](../../fold-groups-v3.md) |
| 09, 11 title part | **Nearly**: the same formula, `weight × (sum × share)`; words of the title are added in the order of their bytes, not of the question. **Of several best passages the one with the smaller id gets the title's part, and the id is a hash; here it is the earliest** | `scoreQuery` and `Titled` in `title_field.zig` |
| 10 coarse steps | **No** | |
| 12 bound | **No**: lists are read whole, so nothing is skipped by a bound | [`postings-design.md`](../../postings-design.md) |
| 13, 16 vectors in two forms | **Other**: cosine of binary32 vectors, from three running sums, the products and the squares of each side, two roots and a division; again in binary64 if one of them overflows. Here it is the sum of the products alone, in eight running sums | `cosineSimilarity` and `cosineWide`, `scoring.zig` |
| 14 weights | **Yes**: the recommendation is its formula | `scoring.zig`, `fuzzy.zig` |
| **Answer** 01 to 08 | **Other**: a list with places and scores; no plan's id, owner, copies or evidence. `ranking` shows ranks and scores | `search_knowledge.result.schema.json` |
| 09 exact and why | **No**: nothing says whether the list is exact. `truncated` does not speak of the list or of a text cut short: it is true when a file in scope was given to the engine and not indexed in full, being too large, unreadable or over a run's byte budget. It belongs to the next row | `completenessOf` and `anySkippedVisible`, `zig/src/ops/service.zig`; `search_knowledge.result.schema.json` |
| 10 to 15 completeness | **Other**: `pending_files` counts files whose text is not read yet, and `truncated` says that at least one was passed over, not how many. The same idea inside one device | the same |
| 16 undisclosed | **No**: hidden files are left out without a word | [`authorization.md`](../../authorization.md) |
| 17 empty lists | **Yes** in part: `answer_policy` and `warnings` speak to a model | the same |
| **Merging** 02 total order | **Yes** within one index; ties by position in the index (Python: by the passage's id), which no other index shares | `hybrid.zig`, `candidateBefore` |
| 01, 03 to 08, 11 to 13, 16 | **No** | |
| 09, 10 cursor | **Other**: `find` has one, bound to a generation, and refuses a stale one. Ranked search has none | [decision 0006](../../decisions/0006-pattern-search.md) |
| 14 fusion | **Other**: by reciprocal rank (k = 60) inside the engine | `hybrid.zig` |
| 15 counts | **No** | |
| **Messages** 01, 02 | **Other**: JSON-RPC 2.0 with schemas for each tool | [`tool-protocol.md`](../../tool-protocol.md) |
| 03 size | **Other**: 8 MiB a line | `max_line_bytes`, `zig/src/interfaces/rpc.zig` |
| 05 to 07 numbers, canonical form | **No** | |
| 10 unknown fields refused | **Yes** | closed schemas |
| 12 codes | **Other**: JSON-RPC numbers such as −32700 and −32006, and names for tools | `rpc.zig`, [`tool-protocol.md`](../../tool-protocol.md) |
| 14 to 16 time, cancel, depth | **No** | |
| 17 text by a second question | **Yes** in kind: `read_chunk`, `read_span`; rights are looked at again | [`contracts/tools/`](../../../contracts/tools/) |
| **Rights** 01, 02, 04, 08 | **Yes**, and well tested: labels before ranking, all of them required, statistics of the visible only | [`authorization.md`](../../authorization.md), `zig/src/core/scope.zig` |
| 03 hidden as if absent | **Yes** for the listed operations; one signal by time is recorded | the same |
| 05 to 07 signed right | **Other**: the host is trusted to name the labels | the same |
| 09, 10 one owner | **Yes** in kind: one writer by `WRITER.LOCK`, rising generations; no term | [`generation-lifecycle.md`](../../generation-lifecycle.md) |
| 11 to 15, 17 age, copies, erasing, signatures | **No** | |
| 16 text is material | **Yes**: `answer_policy` | result schema |
| **Hardware** 01, 02 | **Yes**, trivially: one path, nothing detected | [vision](../hardware-adaptation.md#2-the-switch) |
| 03, 05 forced ways, `approximate` | **n/a**: no second way, and vectors are compared in full | |
| 04 no quiet loss | **Yes** for words. `candidate_k` can lose something only between the two channels | `hybrid.zig` |
| **Versions** 01 | **Yes** by habit: `fuzzy-v1`, `title-field-v1`, `analyzer-v2` | [`contracts/`](../../../contracts/) with `CONTRACTS_VERSION` |

## What was run

`test_a_plan_of_weights_with_the_title_part_keeps_todays_order` builds J2's index with the Python reference, makes a plan of weights for each of its questions, runs it through this folder's model and compares the first ten places with the reference's own.

| | |
| --- | ---: |
| Questions with an answer | 280 |
| Places compared | 1,362 |
| Largest relative difference of a score | below 10^-6 |
| Places held by another passage | 49, in 25 questions |
| of these, where today's two scores are exactly equal | 49 |

A second test does the same for the plans of `both` and `filename`: 1,211 and 188 places, the same files and scores; in 4 places of `both` another passage of the same file, with an equal score.

So a plan of weights with option A's title part gives today's order on this set, except where today's scores tie and the tie is broken by an identity that no other instance has. The same run cuts the index into seven parts, and the joined list equals the one from the whole. This is the **Python** reference. Of the Zig engine only the expression for one word was run, as a copy; the whole engine against these vectors is the next test worth making ([VQ-112](../open-questions.md)).

## The three largest gaps

1. **No plan.** Weights are worked out where the documents are, from their own counts, and words are corrected there. Two instances cannot have one ruler. Everything else waits for this.
2. **No joined answer.** No owner, term or copy in the origin, no report on parts, no order that holds beyond one index, no cursor for ranked search.
3. **No values.** No price, date, brand or stock; so no filters, order, groups or counts by them.

The first is the smallest of the three in code, judging by reading: the arithmetic stays, the logarithm moves.

**Weakest point, by its author.** A table made by reading finds what one looks for. "Yes" here means: a file says so and I saw nothing against it.
