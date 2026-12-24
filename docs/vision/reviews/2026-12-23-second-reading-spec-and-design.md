# Second reading: the draft specification and the engine design

**Reader:** Claude Sonnet 5.6 (`claude-sonnet-5-6`), a different model from the authors (Opus 5.6). 23 December 2026. Branch `verify/S8-r1`, texts as they stand at `076c10af`. This file is being written in five blocks; a block not listed below has not been read out yet.

## Block 1. Claims about today's engine (done)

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

## Block 2. The specification as something to build from (done)

Run: `python3 -m unittest tests.test_vision_spec_vectors` (28 tests, OK). Counted: 154 rules, 275 vectors, 43 rules named by no vector. Own scripts, kept in `SCRATCH/s8r/`: `trees.py`, `doubles.py`, `msgs.py`, `cursor.py`.

What held: 4,500 invented trees from new seeds (5, 6, 7) equal one sort and each other; 1,200 page runs of up to eight pages (771 with more than one page) equal one long list; duplicate keys, NaN, 1e400, a byte-order mark, deep nesting, huge whole numbers, a lone surrogate, unknown fields, non-binary32 weights and 65 groups are refused.

What broke (details in the findings below):

- Two askers with different labels, same plan, same `data_digest`, nothing partial: different lists.
- Two copies of a document that differ in a side value: the model keeps the better-ranked copy, not the copy SPEC-MERGE-03 names; `also_at` depends on the tree's shape (109 of 1,682 and 103 of 1,656 cases).
- `fetch`, `words`, `cards` and `changes` with an ended right, made for other instances and another plan, are accepted by the model; `fetch` with `time_ms` 0 is accepted.
- A cursor with `null` as its score passes the schema and `check_plan`, then crashes the leaf (`TypeError`).
- The model never says `undisclosed: possible`.
