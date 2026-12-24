# Second reading: the draft specification and the engine design

**Reader:** Claude Sonnet 5.6 (`claude-sonnet-5-6`), a different model from the authors (Opus 5.6). 23 December 2026. Branch `verify/S8-r1`, texts as they stand at `076c10af`. The joining of the two texts and the test plan, written on another branch at the same time, were not read.

**Read:** the twelve parts of `spec/` with `conformance-of-today.md`, the model and the test; all of `design/`; tasks S8-T2 and S8-T3; the vision's README, governance and first reading; the parts of `zig/src/`, `contracts/`, format documents and task files named below. **Run:** `python3 -m unittest tests.test_vision_spec_vectors` (28 tests, OK), `spec/reference/doors.py` (its table reproduced to the last figure), and own scripts kept in `SCRATCH/s8r/` (`j2counts`, `trees`, `doubles`, `msgs`, `cursor`, `facet`, `ulp`, `bits`). The Zig engine was not built or run.

**Verdict: fit after corrections.** The direction holds and most claims about today's engine are right. Findings 1 to 8 should be mended before the maintainer is asked to approve the specification or before steps A2 and B1 are cut.

## Findings

### High

**1. "The last one-way step" is not believable as argued.** `design/README.md` idea 3, `store.md` section 1, `from-today.md` ("The only one planned").
The table's three classes let a new *kind* of section be added. Most past one-way steps were not new kinds. Of manifest flag bits 2 to 9, six changed the form of a section that existed (`xxh3_sections`, `lexical_v3`, `text_once`, `lexical_v4`, `state_v3`, `catalog_v6`) and two added one (`filename_sections`, `state_section`) (`manifest.zig`). An older library that meets a new record form inside a `required` kind still refuses. The design's own `HYBSTA04` is such a change.
*Mend:* say it is the last step for adding kinds; say how a changed form of an existing section will travel, or that it stays one-way.

**2. The `kept` table rests on a limit that does not exist.** `store.md` section 2 ("at most 8, as now"); `failures-proposed.md` F-P03 ("More than eight generations kept: refused, as now").
`keep_generations` takes any N of 1 or more; `lifecycle.zig` keeps `min(keep - 1, complete)`; nothing refuses nine. With no `keep_generations` nothing is ever removed. So either `meta` grows with history (the "under 2 KB" estimate falls) or files that a kept generation names are removed. The design also does not say how prune decides that an older generation is complete when its `documents-N` was never written because it was kept (today completeness is "both `documents-N` and `lexical-N` present").
*Mend:* state the bound as new behaviour, or keep the lists elsewhere; restate the completeness rule; test `keep_generations` 1, 2, 20 and none.

**3. SPEC-ANSWER-13's promise is false.** `spec/06-answer.md` ("Two answers with the same `plan_id` and the same `data_digest`, and nothing `partial`, must hold the same lists, byte for byte").
Rights are outside the plan and the digest covers only partition, term and sequence. `doubles.py`: one partition, one plan, labels none and `staff`: same `plan_id`, same digest, lists `['open']` and `['open', 'secret']`. SPEC-RIGHTS-04 ("byte for byte whether hidden documents are there") is also at odds with the note under it, which says the digest moves with hidden documents (VQ-108).
*Mend:* "and the same right"; reword RIGHTS-04 to except `sequence` and the digest, or change what they cover.

**4. Two copies of one result: the text, the model and the shape rule disagree.** `spec/07-merging.md` SPEC-MERGE-03 and 11; SPEC-DATA-12; `reference/model.py` `first_k`.
MERGE-03 keeps the copy of the partition first by its bytes. The model sorts by rank first and keeps the best-ranked copy. `doubles.py`: copies of `x` in partitions `a` (stock 9) and `b` (stock 1), order by stock: the model keeps `b`. Side values may stand in `order` and `filters` (DATA-12 forbids only hash, group, cap). With copies that differ so, `also_at` depends on the tree: 109 of 1,682 and 103 of 1,656 random cases (`trees.py`), against MERGE-11; in those runs the keys, passages and scores did not differ. The test's `unlike_side_values` is never set to true and no vector has it.
*Mend:* decide which copy and which order values win, or forbid side values in `order`; then add vectors.

**5. Rights and time are checked only for `search`.** `reference/model.py` `check_message`; SPEC-RIGHTS-05, SPEC-MSG-14, SPEC-MSG-17; schemas `fetch`, `words`, `cards`, `changes`.
`msgs.py`: a `fetch`, `words`, `cards` or `changes` message whose right has ended, names another receiver, another plan and another collection is accepted; a `fetch` or `words` with `time_ms` 0 is accepted. No vector tries it, so an implementation that hands out text on a dead right passes. The schemas of `words`, `cards` and `changes` demand a right with a `plan_id`, and these messages have no plan. `fetch` has no collection to compare the right with.
*Mend:* say what a right binds to in a message without a plan; add the refusals as vectors.

**6. The counts' "most" is wrong when a part is missing.** SPEC-MERGE-15 ("the truth lies between"); `model.merge_facets`.
`facet.py`: with one silent partition, in 118 of 300 cases the true count is above the stated most (example: true 4, stated at most 3). Nothing in the facet says it speaks of answered parts only.
*Mend:* say so in the answer (or raise the most by the missing documents).

**7. Neither text can express what the app asks today.** `design/plan-and-scoring.md` (the `Plan`), `order.md` A2, `from-today.md`; `spec/04-plan.md`; `conformance-of-today.md` "Plan, all".
`search_field` `both` gives one result per file, with a file-name channel, its own ranks and `matched_terms` in the result; `filename` is another mode. A review of 18 December says the app asks `both` by default. The design says `both` "becomes a plan with the name channel" but the `Plan` holds no one-per-file rule, no `candidate_k`, nothing for the name channel's report. The specification's plan has no file-name channel, no one-per-document result and no filter by root or path prefix. The conformance table does not mention `search_field`. A2 cannot be built to "order changes only within 4 units" for `both` from this text.
*Mend:* write the rule of `both` and `filename` as plan and loop before A2; add roots and path to the plan or say they stay outside it.

**8. The two texts differ in many more places than the four the design lists.** `design/README.md` "Beside the draft specification".

| Matter | Specification | Design |
| --- | --- | --- |
| Group need | `should`, `must` | `may`, `must` |
| Plan fields | `collection`, `fields_version`, `cutter`; `average` and `b` for each field; `at_asker`; word and title lists apart | none of the first three (so a leaf cannot refuse as SPEC-PLAN-06); one `b`; `k_long`; one member for three fields; `reason` (an unknown field to the specification) |
| Limits as bytes | 64 groups, 32 words and 32 title words a group; beyond: `invalid` | 256 groups, 4,096 members, 64 KiB; beyond: `too_expensive`; no limit in memory |
| Time and budget | in the envelope, outside `plan_id` | `budget` inside the plan, so it changes the plan |
| End of the order | key, hash, passage; partition left out, because it repeated a result on page two | ends with the partition key |
| Content hash | SHA-256 of fields and values | "content hash of the file" (today: of its bytes) |
| Cursor | place, groups by text, `data_digest` | groups by a 64-bit number, a states digest, 1,000 results deep |
| Coarse step | a number in the plan | the same, set as a share of the largest score (a planner's rule the specification does not have) |
| States | `skipped`, `mismatch` | `skipped_cannot_match`, `version_mismatch` |
| Could the missing change it | `no`, `no_as_of_cards`, `yes` | a boolean |
| Hidden documents | `undisclosed: possible` whenever rights may not cover all (MUST) | said only if the host asks (`evidence.md`) |
| `require_complete`, `INCOMPLETE` | no such code | used |
| `best_not_sent` | removed | in `Ranked` and in the leaf's budget |
| Logarithm and weights | SHOULD; no logarithm defined; two planners may differ | own series in binary64, "so two planners make the same weights" |
| `must` met by the title | yes (SPEC-PLAN-08) | the kernel returns nothing when a `must` group has no member in the dictionary, though a title could meet it |

*Mend:* one table of names and rules, settled in the joining task, before A2 is cut.

### Medium

**9. The title's tie is three different rules.** SPEC-SCORE-11 gives the title to the earliest of tied passages. The design says "exactly as `Titled` does". `Titled` gives it to the smaller chunk id, a hash of path, lines and text, so today's choice has nothing to do with position. `conformance-of-today.md` says "Nearly" for word order only, and `plan-and-scoring.md` point 3 says no tie moves in a folder index. *Mend:* choose; if earliest, list it among the changes that move once.

**10. The model does not do SPEC-ANSWER-16.** A leaf answer from `search_partition` always says `undisclosed: none`, also to an asker without labels on a partition that holds a labelled document (`doubles.py`). No vector can catch it. *Mend:* implement it and add the vector.

**11. A cursor with `null` as its score crashes the model's leaf** after passing the schema and `check_plan` (`cursor.py`, `TypeError`). A group listed twice is accepted and the last wins. The cursor holds at most 1,000 groups (schema and SPEC-MERGE-09's text); no rule says what an asker does at the next one. *Mend:* refuse `null` where the entry is not a value; say both other cases.

**12. Step A0 cannot meet its measure ("checker's debt list empty") as written.** `interfaces.md`. The `mcp -> rpc` debt is also `rpc.errorCodeOf` (`scripts/check_layers.py`), which the step does not move. Moving `McpArgs` into `mcp.zig` makes `cli.zig`, which builds it, import `mcp.zig`: a new pair. *Mend:* put both into `ops/`.

**13. Steps C1 and C2: two coverage states have no source.** `evidence.md` "What complete means". `meta` keeps `pending`, `unchunked` and `skipped` (`too_large`, `unreadable`, `budget_exhausted`). Nothing stored counts `not_text` or `damaged`, and `budget_exhausted` has no state, so the sum `files_known = ...` cannot be formed from an index. *Mend:* say what is stored, and whether B1 must carry it (a later addition of it is a format question).

**14. Steps E1 and E2 are not deep enough.** `several-indexes.md`. A double needs the file's content hash at query time; today it is only in the source section, read lazily, and `import-json` indexes have none. `Extra` carries a key "only if asked", while doubles always need it. `ss_set_query(set, request_json, ...)` has its arguments elided; errors are not listed; the cursor's text form is not given; how one memory sum is divided among handles is left to the host. *Mend:* give the source of the hash, the signatures and the errors.

**15. An older library is not wholly shut out.** `store.md` section 1, `from-today.md`. Opening and updating are refused. But `ss_import_json` and `searchd import-json` with a number above the floor treat a `MANIFEST` they cannot decode as absent and replace it (`generation_alloc.requireAboveFloor`; `generation-lifecycle.md` says so), and their pruning then removes older files. And "the way back is a fresh index" needs a new or emptied folder, since a full rebuild also decodes the present `MANIFEST` first. *Mend:* say both.

**16. The class `kept` does not refuse by name in an older library.** `store.md` table of classes. An older library cannot know that a question needs kind 12. Today a vector or hybrid question on an index without vectors silently searches words (`search_knowledge` request schema), and that is what it would do. *Mend:* say so, or make the older behaviour a refusal before vectors ship.

**17. F-P04's stated guard contradicts kept files.** `failures-proposed.md`: "each section repeats the generation it was made for in its header, and a reader compares". The documents and lexical headers hold no generation, and a kept file is by definition from an older one. *Mend:* drop the sentence or design the field.

**18. VD-37 is stated more strongly than the texts allow.** `spec/decisions-proposed.md`. Principle 5 says rights come before ranking where the data is; it does not say a hidden document leaves no trace. That is SPEC-RIGHTS-04 and today's authorization rule. Principle 3 names "late, refused, skipped, old, inexact", not hidden. So the principles do not contradict "to the letter"; principle 3 collides with the stricter no-trace rule. The proposed wording is reasonable, and it should be put with what still leaks (finding 3, VQ-108) and with the design's opposite choice (finding 8).

**19. Three figures in the design are wrong or stale** (claims 5, 11, 15 below): 166.9 MB, "15 to 25 ms", "108 to 127 ms". The last one is the basis of "if a real phone's first question is over 50 ms".

### Low

**20. Steps B3 and C0 leave a builder to invent.** B3: `ss_trim` frees tables that running questions borrow; only the cache has readers counted today, and the way a question takes and gives back a table is not written. `question_bytes` 0 means no limit by default, against principle 8 ("work has a limit, always"), without saying so. C0: "at least 160 cases" has no method: who writes them, the mix, and whether 160 can show the gain C2 asks for.

**21. 43 of the 154 rules are named by no vector** (275 vectors). Some cannot be; these can and matter: the second look at rights (MSG-17), the `undisclosed` flag (ANSWER-16), which copy is kept when copies differ (MERGE-03).

**22. Small slips:** "7.0 and 16.1 MiB" in the reverse order of the corpora named before it (claim 13); the 2.1 times of part h was measured on 8-bit vectors, the engine's are binary32 (claim 22); the 7.2 s build is from a cell marked NOT WARM (claim 23).

## What held under trial

- 4,500 invented trees from new seeds equal one sort and each other; 1,200 page runs of up to eight pages (771 with more than one) equal one long list.
- Equal bits: `doors.py` gives the authors' table; 200,000 contributions at edge values (counts around 2^24 and 2^32-1, the ends of the ranges) equal an exact-fraction computation of my own. No door was found that rules 02, 03, 04, 06, 08 and 09 leave open within Python. A second processor was not tried.
- Refused as they should be: duplicate keys, NaN, 1e400, a byte-order mark, deep nesting, huge whole numbers, a lone surrogate, unknown fields, weights that are not binary32, 65 groups.
- A2's "within 4 units in the last place": moving one word to the end of a sum of up to 32 words never changed it by more than 4 units in my draws (`ulp.py`).

## Gaps nobody wrote

For a design that is to be finished and cut into tasks:

1. **Cutting into passages.** A cutter is only a name (`md-section-v1`, `record-v1`, `one`); no rule or vector defines any (VQ-106). Without it two instances cannot agree on counts.
2. **The other operations.** `find`, `scan`, `read_span`, `outline`, `list_files` and `profile` have no story across several indexes or over the network, apart from `fetch`.
3. **Today's contracts and the Dart binding:** what of contracts 2.12.0 maps to which message, and what a host changes. One table row in `interfaces.md` is all.
4. **Moving a phone's index:** the steps at first update, a rollback of the app, a synced folder, the space needed, what the user sees.
5. **Observability:** what an instance records and counts, and how a wrong answer in a tree is traced, without recording questions.
6. **What is measured on a phone:** `order.md` asks for library size, open, memory and first question "on a real phone", with no device, method or threshold.
7. **Keys and signatures** are undecided (VQ-109), so no rule that rests on them can be built.

A testing plan is being written separately and is not judged here.

## Claims about today's engine

Checked against `zig/src/`, the format documents, the task files (S6-T48 and S6-T27 on their branches) and `measured-baseline.md`. One row is one claim or one group of figures from one source.

| # | Claim (where) | Result | Evidence |
| --- | --- | --- | --- |
| 1 | C interface has 19 functions (design README, part j) | right | 19 `ss_` exports in `interfaces/abi.zig`; the "21 names" are those 19 plus two linker symbols (S6-T64, T4) |
| 2 | `decodeV2` refuses an unknown flag before anything else (part b) | right | `manifest.zig` `decodeV2`: magic, version, flags |
| 3 | Flags 0 to 9 in use, bit 10 free (part b) | right | `known_flags_v2` |
| 4 | Older writers refuse a folder with the new flag (from-today) | right, with a gap | `apply.zig` decodes the present `MANIFEST` with `try`, also under `fresh`. So "a fresh index" works only in a new or emptied folder, which the text does not say |
| 5 | 166.9 MB for one changed file at 100,000 files is what it costs today (part b) | **wrong** | `measured-baseline.md` (the S6-T39 note) says this figure is from before the later changes and was not taken again |
| 6 | 24.4 MB, 79 % the waiting list; 116 bytes x 80,000; 15.1 and 12.6 (part b) | right | S6-T58 |
| 7 | An update that changes nothing writes nothing (part b) | right | `generation-lifecycle.md` |
| 8 | S6-T68 table: bytes, times, memory, open, entry sizes, line counts (part b) | right | 17 figures compared with S6-T68 |
| 9 | Delta folded above max(1,024, count/8) (part b) | right | S6-T68 |
| 10 | "at most 8, as now" older generations are kept (part b, section 2) | **wrong** | `lifecycle.zig` keeps `min(keep - 1, complete)`; `keep_generations` is any N of 1 or more. See finding on the `kept` table |
| 11 | Label statistics take "15 to 25 ms on the bases of the baseline" (part b, section 4) | **wrong** | Not in `measured-baseline.md`. The number is in `reviews/2026-12-18-s6-t54-*.md`, and there it is the whole first search after an open; the statistics part of it is 8.6 to 13.1 ms |
| 12 | Held at open 29.5 to 3.9 and 211.5 to 5.8 MiB; cache 8 MiB, lists under 32 postings not kept, one record per 64 words (part c) | right | S6-T48 on its branch |
| 13 | "After a set of questions 7.0 and 16.1 MiB" (part c) | figures right, **order reversed** | The sentence before lists natural text first, then the large vocabulary. After questions natural text is 16.05 and the large vocabulary 6.97 |
| 14 | First question 10 to 18 % slower (2.46 to 2.70 ms), open 7 to 12 % faster (part c) | right (one open cell is 13 %) | S6-T48 |
| 15 | Making the folded-key map takes "2.5 ms on natural text, 108 to 127 ms on the term-heavy base" (part c) | **wrong** | These are whole first-query times, before and after S6-T48: 2.46 to 2.70 and 107.80 to 127.36. They are not the walk, and "108 to 127" is not a range. S6-T48 puts the walk near 30 ms of the first query at 24,000 files |
| 16 | 46.6 to 45.7 MiB; NFR-13 64 MiB; S6-T56 6,175,417 postings | right | S6-T68, CAP-19, S6-T56 |
| 17 | Names in part c and from-today (`scope.Folder`, `Statistics`, `Loads`, `buildPositionTables`, `Bm25Term`, `BoundedTop`, `apply.zig` 5,197 lines, `r-legacy`, three layer debts) | right | grep of the source and `scripts/check_layers.py` |
| 18 | Logarithm inside each contribution (part a, conformance, `scoring.zig` line 30) | right | read |
| 19 | Groups are appended after the plain words; a path prefix narrows candidates, not statistics (part a) | right | `fuzzy.scorerTerms`, `engine.queryTraced` |
| 20 | Member weights are 1.0 or 0.5 (part a) | right | `fuzzy.weightOf`, `fold.zig` |
| 21 | Fixed vector widths in five files; no detection, no threads (part h) | right | `@Vector` in exactly those five |
| 22 | A dot product was 2.1 times faster (part h) | right number, **misleading** | The check was 8-bit vectors with `dotprod` (`zig-feasibility.md`); the engine's vectors are binary32 |
| 23 | `scan` 796 ms, build 7.2 s (part h) | right | baseline; the 7.2 s cell is marked NOT WARM, not said |
| 24 | Exact copies and packs: 29/38 and 12/12, 6 % slower, 0 to 8 of 11, 125.9 MB (part d) | right | `local-context-score.md`, S6-T27, S6-T6 (CAP-21) |
| 25 | nDCG@10 0.6866 against 0.5562; 47 of 480 queries (part e) | right | `relevance-benchmark.md` |
| 26 | Conformance: title part "Nearly: the same formula", only word order differs | **wrong** (incomplete) | `engine.zig` `Titled` gives the title to the chunk with the higher score and, when tied, the smaller chunk id by bytes; the id is a hash of path, lines and text. SPEC-SCORE-11 says the earliest |
| 27 | Conformance: today's question is "text, `top_k`, `candidate_k`, roots, a path prefix" | **wrong** (incomplete) | `search_knowledge.request.schema.json` also has `search_field`: `content`, `filename`, `both`; `both` changes the unit of a result (one per file). It appears nowhere in the table |
| 28 | Conformance: vector search without vectors falls back to words; 8 MiB line; -32700 and -32006 | right | schema text, `rpc.zig` |
| 29 | Conformance: 280 questions, 1,362 places, 49 held by another passage in 25 questions | right | re-run with a scratch script (`SCRATCH/s8r/j2counts.py`): 280, 1362, 49, 25. The test itself asserts only more than 200 and 1,000 |

**Count:** 29 rows: 22 right (one of them with a gap, one of them with one cell a point outside), 6 wrong (rows 5, 10, 11, 15, 26, 27), 1 right in its figures but not in its order (13), and row 22 is right but misleading (counted among the 22). Could not check: the Android statement of part c (its own author says so), and every "guess" and "arithmetic" line, which were not counted as claims.

## What I could not check

- Anything that needs the Zig engine built or run; every timing and memory figure is compared with its source document, not measured.
- Equal bits on a second processor or language.
- `analyzer-v2` against Unicode 13.0.0 beyond the vectors.
- Android behaviour of mapped pages (part c says it was not checked).
- Guesses and arithmetic marked as such by the authors, except where a row above says otherwise.
- Small writes (part g), the machine (h), the network (i) and other searches (k) were read for contradictions, not for depth: their steps cannot start soon. Vector files were run, not read one by one.

## What I would ask the maintainer first

1. Is "one more one-way step, for adding kinds; changes of form may still be one-way" acceptable (finding 1)? B1 should not be cut before this is answered.
2. Must the first specification and step A2 cover `both`, `filename`, roots and path prefix (finding 7)?
3. VD-37, together with the digest that moves when hidden documents change (findings 3 and 18).
4. Whole-number or binary32 vectors (the design's fourth difference), before any host stores vectors.
