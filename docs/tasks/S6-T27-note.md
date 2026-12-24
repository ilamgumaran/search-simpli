# S6-T27 note: more than one passage per file, and exact copies collapse (ruling 1)

**State:** builder's note, 30 Nov 2026, read and measured on `main` at `fc8058c` ·
**Task:** [S6-T27](S6-T27.md) · **Specification:** [H5](../plans/2026-11-22-text-search-implementation-spec.md#h5-the-relevant-parts), items 1 and 3 ·
**Capability:** CAP-26, drafted below

Every line reference is to `fc8058c`. Every number was measured with `main`'s `ReleaseSmall`
`searchd` (built from a `git archive` of `fc8058c`) by the probes in
[`docs/evidence/s6-t27/part1/`](../evidence/s6-t27/part1/), whose outputs are beside them (the
scratch path written `<scratch>`). "From the code" marks what was read, not run.

## 1. Where a file is cut to one result today

- **`both`.** Since S5-T2 a score-level merge, one result per file
  (`zig/src/core/filename_field.zig:706`, `merge` at `:713`). `rankChannels` first finds each file's
  best body chunk, the higher BM25 and then the smaller chunk id (`:976-1004`, kept in
  `slot_of_file`). `merge` offers each file once, at that chunk, with the score body + the file's
  title part, to a bounded top of `top_k` (`MergedTop`, `:716`); a file that only its title matches
  is offered at its first chunk (`:727-732`). With no title part at all the first `top_k` of the
  body channel are taken as they are (`:737-738`). A detached engine (no folder, no title field)
  fuses the two channels by RRF instead, again one hit per file (`fuse`, `:1009-1022`, cut at
  `:1019`); every interface opens a folder (`snapshot_open.openScoped`: the C interface
  `abi.zig:144`, the command line `cli.zig:1016`, `serve` and `mcp` `rpc.zig:65`), so only tests
  reach `fuse` under `both` (from the code). The Python reference does the same per path
  (`src/search_platform/core.py:1617-1628`, cut at `:1660-1662`).
- **`content`.** No cut per file. The ranking is per chunk (`hybrid.searchSparseTraced`,
  `zig/src/core/hybrid.zig:461`): every matched chunk in scope is offered to a bounded top of
  `candidate_k` per channel (`:476-494`), fused, and cut to `top_k` (`:563-565`). Measured on the
  judged set: 1,617 results (typed) came from 1,483 distinct files, and 1,158 (query words) from
  1,026, so a file already gives several passages under `content`.
- **`filename`.** One result per file name, at the file's first chunk (`fuse`, `:1012`). A file has
  one name, so there is nothing more to give.

So `per_file` can only mean something under `both`. Under `content` a file already gives as many
chunks as rank, and under `filename` a file has one name: **a `per_file` above 1 is accepted
there and has no effect** (no result changes; only `ss_query`'s `request` echo names the value), as
ruling 2 allows; the documents say so. (Corrected in Rework 1, ruling R5: this said "no field is added".)

## 2. Where a result list is built and cut to `top_k`, and what a deeper fetch costs

| Field | Built | Cut to `top_k` | Candidates beyond the cut |
| --- | --- | --- | --- |
| `content` (every interface but the command line) | `engine.queryTraced` (`engine.zig:238`) → `hybrid.searchSparseTraced` | `hybrid.zig:565`; the caller's buffer is `top_k` long (`abi.zig:319`, `engine.zig:169`; `serve` keeps one of the corpus's size, `rpc.zig:73`) | the request's `candidate_k` per channel, sorted (`:511-561`) and dropped |
| `content`, command line | `engine.queryOneShotTraced` (`engine.zig:511`) | the same | every matched chunk: `candidate_k` is the chunk count (`:518`) |
| `both` | `filename_field.merge` | `MergedTop` of `top_k` (`:716`) | every touched file is scored (`scoreQuery`, `:783`); only `top_k` are kept |
| `filename` | `rankChannels` then `fuse` | `:1012` | `candidate_k` file names |

What a deeper fetch costs, from the code: under `content` in `lexical` mode the bounded top keeps
`candidate_k`; to see past it the query runs again with a larger depth (tokenising, the postings
walk and the ranking again). In `lexical` mode a larger depth does not change the order of the
first entries (the bounded top keeps exactly the first entries of a full sort under a strict total order, `hybrid.zig:278-280`), so a second run
returns the first run's list followed by more. In `hybrid` and `vector` mode it does change it: a
chunk past the semantic depth gains a semantic rank and so an RRF part. Under `both` the scores of
every touched file are already in hand (`scoreQuery`), so a deeper fetch is only a larger body top
(`rankChannels`, `:996`) and `MergedTop` over the same score arrays, no second postings walk. Under `filename` it is `rankChannels` again with a larger depth, which keeps
the order (one channel).

A rough measure of depth, `serve` on `timing-10k` (wall time per request through the pipe, median
of 200 after 20; `fetch-cost-main.txt`; not a timing run, load 2.2):

| Query, field | `top_k` 10, `candidate_k` 100 | 100, 100 | 10, 200 | 100, 400 |
| --- | ---: | ---: | ---: | ---: |
| `system`, content | 0.113 ms | 0.195 | 0.140 | 0.267 |
| `system`, both | 0.230 | 0.934 | 0.283 | 1.155 |
| `hybrid retrieval`, content | 0.065 | 0.148 | 0.082 | 0.189 |
| `hybrid retrieval`, both | 0.173 | 0.898 | 0.230 | 1.020 |
| `bazecha`, content | 0.024 | 0.043 | 0.024 | 0.043 |
| `bazecha`, both | 0.125 | 0.420 | 0.152 | 0.381 |

Most of the `top_k` 100 cost under `both` is writing 100 results with their `match_sections`; a
deeper fetch that returns only `top_k` results pays the ranking, not the writing.

## 3. The judged set and the usage scenarios: crowding by identical passages

**The whitespace rule** (ruling 3, used here and built so): a passage's text, as bytes; the six
ASCII whitespace bytes (tab 0x09, line feed 0x0A, vertical tab 0x0B, form feed 0x0C, carriage
return 0x0D, space 0x20) are whitespace; every run of them becomes one space; a leading and a
trailing run are removed. Nothing else changes: no case fold, no Unicode space, no NFC. Two
passages are copies when the results are equal byte for byte.

**The judged set** (`crowding.py`, over the 724 first-ten lists of `judged_raw.py`: 181 questions,
two forms, `both` and `content`, `searchd evidence --top-k 10`; the scorer's `direct` surface gave
byte-identical evidence for all 181 in every column):

| Field / form | Lists | Lists with copies | Places the copies take | Results |
| --- | ---: | ---: | ---: | ---: |
| `both` / typed | 181 | 10 | 10 | 1,600 |
| `both` / query words | 181 | 12 | 22 | 1,106 |
| `content` / typed | 181 | 9 | 14 | 1,617 |
| `content` / query words | 181 | 12 | 18 | 1,158 |

The crowded questions (copies in brackets): `both`/typed `about-10`, `form-10`, `name-01`,
`name-05`, `phrase-05`, `phrase-09`, `span-02`, `spell-04`, `syn-08`, `word-02` (1 each);
`both`/query `about-10` (1), `cur-02` (4), `cur-04` (1), `phrase-05` (1), `phrase-09` (1),
`span-01` (2), `span-02` (1), `spell-04` (1), `syn-03` (1), `table-03` (1), `where-10` (7),
`word-02` (1); `content`/typed `about-10` (2), `form-10`, `name-01`, `name-05`, `phrase-09`,
`span-02` (1 each), `spell-04` (4), `syn-08` (1), `word-02` (2); `content`/query `about-10` (2),
`cur-02`, `cur-04`, `name-01`, `pair-01`, `phrase-09` (1 each), `span-02` (3), `span-08` (1),
`spell-04` (2), `syn-03`, `table-03` (1 each), `word-02` (3).

Which files the copies come from (every copy group in those lists): `archive/sourdough-copy.md`
with `home/recipes/sourdough.md` (37 groups), `archive/house-notes-2024.md` with
`home/house/house-notes.md` (6), `archive/boiler-2025.md` with `home/house/boiler.md` (6),
`archive/committee-2025.md` with `toolshare/docs/committee.md` (2), and three groups of the
generated committee minutes (`toolshare/meetings/2026-0?-committee.md`, 3 to 8 files each, whose
filler sections repeat word for word). **No log crowds a list**: the server and desk logs' lines
differ in their times and numbers, so no two of their chunks are byte-identical. The specification's
"repeated logs" fault is not in this judged set.

Two facts the build must live with:

- An archive copy **ties** its original (the same body BM25) and comes first by path
  (`archive/` < `home/`): in `both`/typed `span-02`, `archive/sourdough-copy.md` 7-11 (9.6355) is
  third and `home/recipes/sourdough.md` 7-11 (9.6355) fourth. Collapsing into the best-ranked one
  keeps the archive copy and lists the original in `also_in`. The scorer counts a passage only from
  a result's citation, so a question whose answer file is the original can lose its complete answer
  under `collapse = exact`, though the original's place is named. The Report counts both readings.
- The committee minutes' repeated sections are distinct notes sharing boilerplate; `exact` folds
  them as copies because their text is the same.

**The usage scenarios** (`scen_crowding.py`, `scen_requery.py`; the 113 scenarios through a wrapper
that logs every `searchd` call, `--skip-scale --skip-dart`): 246 calls; 69 result lists carry
passage text (47 `evidence`, 11 `query`, 2 `search`, 3 `serve`, 6 `mcp`), 84 results, **0 with
copies**. The 75 plain `query` calls (no text in their output) asked again as `evidence` with the
same arguments (10 more failed by design or found their index gone): 95 results, **0 with copies**.

## 4. The two-passages kind, one by one

`both`, top 10, on `main` (`two_passages.py`, `two-passages-main.txt`). For each question, what
`both` cites for the answer file and which part it holds; then every chunk of that file the query
matched, from `serve` under `content` (`top_k` 100), with its body score (lexical less its title
part) as a share of the file's best chunk's. A part is a line the answer needs.

| Question | Form | `both` today: file rank, cited lines, parts held | The other part's chunk: body share of the best | With `per_file` 3 and the 50 % floor (from these shares) |
| --- | --- | --- | --- | --- |
| `span-01` (`otto-week.md`, lines 25 and 33) | typed | 1, 31-33, part 2 | 23-26: 51 % (11-14 at 57 % comes before it) | both parts |
| | query | 1, 31-33, part 2 | 23-26: 57 % | both parts |
| `span-02` (`sourdough.md`, 10 and 14) | typed | 4, 7-11, part 1 | line 14's chunk (12-14) is not matched | not complete |
| | query | 4, 1-2, none | 7-11 (part 1) 93 %; 12-14 not matched | not complete |
| `span-03` (`committee.md`, 5 and 9) | typed | 1, 7-10, part 2 | 3-6 not matched | not complete |
| | query | 1, 7-10, part 2 | 3-6: 32 % | not complete |
| `span-04` (`garden-diary-2025.txt`, 268-270 and 688-690) | typed | 2, 637-717, part 2 | 234-313: 80 % | both parts |
| | query | 2, 637-717, part 2 | 234-313: 66 % | both parts |
| `span-05` (`car-notes.md`, 7 and 11) | typed | 2, 9-12, part 2 | 5-8: 52 % | both parts |
| | query | 1, 9-12, part 2 | 5-8: 77 % | both parts |
| `span-06` (`cornwall-2026.md`, 5 and 11) | typed | 1, 8-12, part 2 | 3-7: 74 % | both parts |
| | query | 1, 8-12, part 2 | 3-7: 80 % | both parts |
| `span-07` (`lending-rules.md`, 5 and 13) | typed | 2, 3-6, part 1 | 11-13: 36 % | not complete |
| | query | 2, 3-6, part 1 | 11-13: 39 % | not complete |
| `span-08` (`boiler.md`, 9 or 1, and 17, 5 or 4) | typed | 1, 15-18, part 2 | 5-10: 61 % (19-21 at 62 % before it) | both parts |
| | query | 1, 5-10, part 1 | 15-18: 82 % | both parts |
| `span-09` (`pongal-samayal.md`, 5 and 10) | typed | 2, 3-7, part 1 | 8-12 not matched | not complete |
| | query | 1, 8-12, part 2 | 3-7: 97 % | both parts |
| `span-10` (`calendar-autumn.md`, 9 and 14) | typed | 1, 11-15, part 2 | 5-10: 52 % | both parts |
| | query | 1, 11-15, part 2 | 5-10: 52 % | both parts |
| `span-11` (`inventory.yaml`, 92-93 and 26-27) | typed | 5, 1-88, part 2 | 86-132: 89 % | both parts |
| | query | 3, 86-132, part 1 | 1-88: 100 % | both parts |

Complete today: 0 and 0 of 11. Predicted from these shares with `per_file` 3: **7 typed and 8
query words**, if no extra passage pushes an answer file out of the first ten. The four that
cannot be reached by any floor are the ones whose second part's chunk the query does not match
(`span-02`, `span-03` typed, `span-09` typed) or matches at 32 to 39 % (`span-03` query,
`span-07`). Ruling 8's bar is 8; typed is predicted one short. The floor stays at the
specification's 50 %, not tuned to the set (ruling 8); the Report gives the measured numbers.

## 5. Near copies: the measurement for H5-Q3 (not built)

`near_copies.py`, `near-copies-main.txt`. Passages are the chunks the Python reference cuts
(`search.py index`), which agree with `searchd`'s here: all 391 distinct passages `searchd`
returned over the 724 lists are among the reference's 454 chunks. Two measures between passages
A and B:

- **line set**: the lines, each normalised by the whitespace rule, empty lines dropped, as a set;
  |A ∩ B| / |A ∪ B|;
- **word 3-shingles**: the words (runs of letters and digits, case-folded), every 3 consecutive
  words as a set (a passage of fewer than 3 words is one shingle); |A ∩ B| / |A ∪ B|.

**Copy cases**, which should fold: each chunk of the judged set's nine copy files (the
`archive/*` and `*-draft` files the judgments name as `stale`, the sourdough copy, the shopping
copy) against its current file's chunk with the highest line-set share, leaving out a section the
other file does not have (share 0): 24 pairs, 8 byte-identical, **16 not**. **Template cases**,
which should stay apart: a new slice of 40 notes made from four templates with invented names
(a trip slip that differs in the child's name, a vet note in 2 or 3 of 6 lines, a class note in 4
of 8, a four-line tool loan record in one line, the case the specification names), seed 2711;
every pair of chunks at the same place in two notes of one template: 360 pairs, 180 identical (a
template's fixed section), **180 not**.

| Measure | Threshold | Copy pairs folded (of 16) | Template pairs folded (of 180) |
| --- | ---: | ---: | ---: |
| line set | 0.4 | 8 | 144 |
| line set | 0.5 | 6 | 107 |
| line set | 0.6 (3/5) | 3 | 91 |
| line set | 0.7 | 2 | 45 |
| line set | 0.8 | 1 | 0 |
| line set | 0.9 | 0 | 0 |
| word 3-shingles | 0.4 | 6 | 180 |
| word 3-shingles | 0.5 | 4 | 180 |
| word 3-shingles | 0.6 | 4 | 139 |
| word 3-shingles | 0.7 | 2 | 63 |
| word 3-shingles | 0.8 | 1 | 45 |
| word 3-shingles | 0.9 | 0 | 0 |

The copy pairs' shares run from 0.20 to 0.83 (line set) and 0.00 to 0.80 (shingles): the judged
set's stale and draft files are **edited** copies, with a third to four fifths of a section's lines
changed, not copies with one line off. The template pairs share 0.29 to 0.75 of their lines and
0.58 to 0.88 of their shingles, because a template's fixed words dominate. The 3/5 the consuming
application chose folds 3 of 16 copies and 91 of 180 template pairs here.

**Recommendation.** Neither measure separates the two kinds on this material: the only thresholds
that keep every template pair apart (line set 0.8, shingles 0.9) fold 1 and 0 of the 16 copy
pairs, and word shingles are worse than line sets at every threshold because shared template
words count for them. Do not build `near` as hiding results; if it is built, make it a visible
grouping beside each result (H5-Q3's last option), or decide a file's copy by item 4 (which copy is
current) rather than by a passage threshold, and take `exact` as the only collapse that hides.

## 6. The design built (rulings 2, 3, 4 and 6)

- **`per_file`** (1 to 5; default 1), under `both` only. Above 1, after each file's first result
  come up to `per_file − 1` more chunks of the same file, each with a body BM25 at least half of
  the file's best chunk's (`body_score ≥ 0.5 × best`), in body score order and then by chunk id,
  as the best chunk is chosen (`filename_field.zig:994`). Each result carries `same_file_rank`
  (1 for the file's first). A file that only its title matched has no body score and gives no
  more. An extra chunk's `score` is its body BM25 plus its file's title part (the merge's own sum
  for that chunk), its `ranking.lexical.score` its body BM25 and `rank` null (the body channel
  ranks files, not chunks), its `ranking.filename` and `title` its file's. **`top_k` counts
  results**: the extra passages take places in the first `top_k`, and the files they push out are
  what ruling 8's "no other kind loses" measures. Under `content` and `filename` a value above 1 is
  accepted and changes nothing (section 1).
- **`collapse`** (`none`, the default, or `exact`). With `exact`, results are walked in rank order;
  a result whose passage equals (the whitespace rule) one already kept is left out. Every kept
  result carries `also_in`, every other chunk **in the request's scope** (its roots, its labels and
  its path prefix: `hybrid.inScope`, the test that admits a candidate) with the same passage, as
  `{root_id, path, start_line, end_line}`, ordered by `root_id` then `path` (bytes), then
  `start_line`, then `end_line`, at most 20; `also_in_more` counts the rest and is present only
  when there were more. `also_in` is `[]` on a result with no copy. Copies are found by one pass
  over the chunks (`passages.findCopies`): each chunk's text is compared with each kept result's
  under the whitespace rule, streaming both and stopping at the first byte that differs, and a
  chunk that is equal is then tested against the request's scope. (Part 1 planned a token-count
  prefilter before the compare; the build does without it, and Part 2's Report measures what the
  pass costs.) A chunk out of scope is never listed or counted (ruling 4).
  `near`, or any other value, is refused as an invalid argument: "collapse must be none or exact".
- **Fetching** (ruling 3). With one channel (every `both` and `filename` request, which are
  lexical; `content` in `lexical` mode; and `content` in `hybrid` mode with no query vector, where
  the lexical channel is the only one) the engine takes candidates in rank order until `top_k`
  distinct passages are kept; when the request's depth runs out first it fetches again with the
  depth doubled, which keeps the order (section 2), until `top_k` are kept or the matched chunks
  (under `content`) or files (`both`, `filename`) run out. **The bound** is every chunk or file the
  query matched in scope, reached in at most ⌈log₂(matched ÷ candidate_k)⌉ + 1 rounds under
  `content` and `filename`; under `both` the rounds reuse the scores (section 2). With a query
  vector (`hybrid` or `vector` mode) a deeper fetch would reorder the results, so **the fetch there
  stays within the request's `candidate_k` per channel**: when the copies fill it, fewer than
  `top_k` come back, and raising `candidate_k` gives more. This is the one place ruling 3's "never
  fewer than exist" holds only within the request's depth; it is a decision for the maintainer.
- **Both fields** (ruling 6): **collapse first, then per file.** Collapse decides which files are
  represented, so a copy file that adds nothing gives nothing; then each kept file's extra chunks
  follow it, each also skipped when its passage equals a result already listed (it is then in that
  result's `also_in`). The other order would let a file whose first result collapsed away still
  place extra chunks "after" a result that is not there. The list is cut at `top_k` results.
- **Defaults** (ruling 5): with `per_file` 1 and `collapse` `none` the code path is `main`'s, the
  fields are never written, and the request is parsed as before; sending `per_file: 1` or
  `collapse: "none"` gives the same bytes as sending neither.
- **Every interface** (ruling 6): `ss_query`'s options JSON (`per_file`, `collapse`); the Dart
  `query(perFile:, collapse:)`; the RPC and MCP `search_knowledge` request; the command line's
  `--per-file N` and `--collapse none|exact` on `query`, `evidence` and `search`; the Python
  reference's `search` and `context_envelope` and its tool server. The new result fields are
  written last in each result object, after every existing field, so no existing key moves.

## 7. The capability record (drafted)

The next free number is **CAP-26**: `main` and every remote branch, `hold/S6-T25-S4` included,
stop at CAP-25 (`git ls-tree` over every `origin/*` branch); the next requirement numbers are
FR-43 and NFR-21.

> **CAP-26: more than one passage per file, and exact copies collapse.** Status: Implemented
> (S6-T27). Use cases UC-006, UC-007, UC-002.
>
> - **FR-43** `per_file` (1 to 5, default 1): under `both`, a file gives up to that many chunks,
>   in body score order, each at least half its best chunk's body score, after its first result,
>   each with `same_file_rank`; accepted and without effect under `content` and `filename`; a value
>   outside 1 to 5 is refused as an invalid argument. `top_k` counts results.
> - **FR-44** `collapse` (`none` default, `exact`): results whose passages are equal after the
>   whitespace rule collapse into the best-ranked one, which carries `also_in` (at most 20, ordered
>   by root, path, lines) and `also_in_more`; only chunks in the request's scope are compared,
>   listed or counted; with one channel (lexical, or no query vector) the engine keeps fetching
>   until `top_k` distinct passages or the matches run out, and with a query vector within
>   `candidate_k`; `near` is refused.
> - **FR-45** with both fields, collapse runs first, then per file; an extra chunk equal to a listed
>   passage is left out.
> - **NFR-21** with neither field, or both at their defaults, every answer on every interface is
>   byte for byte the answer before; the cost of a set field is measured and stated, not bounded.
> - Contracts: 2.11.0 (additive). Invariants: INV-03 (pre-rank authorization: `also_in` is filtered
>   by the same scope test as candidates), INV-08 (deterministic order: `also_in` is fully ordered,
>   ties as the ranking's).

## 8. The contract step

Additive only: two optional request fields and three optional result fields, so **contracts
2.10.0 → 2.11.0** and **the Dart package 0.12.0 → 0.13.0**, minor steps by `CONTRIBUTING.md`'s
practice since 2.0.0 (every additive change a minor step; S6-T24's builder noted there is no
written rule for the size, and the same holds). Nothing a caller gets today changes.

- `contracts/tools/search_knowledge.request.schema.json`: `per_file`, `collapse`.
- `contracts/tools/search_knowledge.result.schema.json`: in each result, `same_file_rank`,
  `also_in`, `also_in_more`.
- `contracts/search-tool.schema.json` (the shared evidence envelope and `ss_query`'s options) and
  `contracts/tool-request.schema.json` (the RPC request shapes): the same fields.
- `contracts/CONTRACTS_VERSION`: 2.11.0, so `ss_version` and MCP `serverInfo.version` read 2.11.0
  and the natives change (the version is compiled in, and `per_file` and `collapse` are library
  code).
- `zig/include/search_simpli.h`: `ss_query`'s options comment names the two fields and the result
  fields.
- Dart: `SearchSimpli.query` gains `perFile` and `collapse` (`Collapse.none`, `Collapse.exact`);
  `SearchResultItem` gains `sameFileRank`, `alsoIn` (`AlsoInEntry`: root id, path, lines) and
  `alsoInMore`; the CHANGELOG says so.

The specification's shape fits the code as it is, so the build goes on (ruling 1).
