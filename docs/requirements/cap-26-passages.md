# CAP-26 — More than one passage per file, and exact copies collapse

Status: Implemented on `task/S6-T27` (S6-T27; two Verdicts PASS with findings, two reworks; brought up to `main` and timed on 23 Dec 2026; tested after a refresh and **merged on 24 Dec 2026 as `3ff17cbe`, package 0.14.0, contracts 2.13.0**) · filed by the
orchestrator on 30 Nov 2026 from the implementation specification's H5, items 1 and 3; recorded for the
maintainer's review · measured in the [note](../tasks/S6-T27-note.md), built by [S6-T27](../tasks/S6-T27.md).
Not Validated

**Numbering.** On `main` at `fc8058c` and on every remote branch (`hold/S6-T25-S4` included) the highest ids are
CAP-25, FR-42, NFR-20 and CFT-37. This record takes **CAP-26**, **FR-43** to **FR-45** and **NFR-21**. It adds no
CFT.

## 1. Proposal

- **Problem.** Under the `both` field a file gives one result, its best chunk, so a question whose answer is two
  passages of one file was answered completely 0 times of 11 on the judged set. And copies of one passage (repeated
  logs, duplicated notes) take places in the first ten that other files would have had.
- **Who it serves:** a human user (an answer in two places of one note; one entry for a note kept in three
  folders); an agent user (fewer repeated passages in its evidence budget, and where the copies are); a
  contributor (one rule for "the same passage", the same in the Python reference).
- **HIO tie:** organic. The person's own notes, as they keep them, copies included.
- **One-line success notion:** a caller who asks gets a file's next passages after its first, or one entry per
  passage with its copies named, and a caller who does not ask gets exactly what it got before.

## 2. Motivating use case(s)

- Primary: [`UC-006`](../use-cases/uc-006-directory-filename-search.md), the `both` field's file-and-passage
  search.
- Also: [`UC-007`](../use-cases/uc-007-family-folders-on-a-phone.md) (copies across a family's folders, through
  `ss_query` and Dart); [`UC-002`](../use-cases/uc-002-codebase-agent.md) (an agent's evidence budget).

## 3. Functional requirements (new)

| ID | Requirement (testable) | New / changes | Traces to |
|---|---|---|---|
| FR-43 | `per_file` (an integer 1 to 5, default 1; a JSON null is the default) on `ss_query`'s options, the RPC and MCP `search_knowledge` request, the command line (`--per-file N` on `query`, `evidence`, `search`), Dart (`perFile`) and the Python reference. Under `both`, above 1, a file gives up to that many chunks: after its first result, its next chunks in body score order (a tie in reading order: first line, then last line, then chunk id), each with a body score at least half the file's best chunk's; each result then carries `same_file_rank` (1 for the file's first). `top_k` counts results. Under `content` and `filename` a value above 1 is accepted and changes nothing. A value outside 1 to 5, or not an integer, is refused as an invalid argument: "per_file must be 1..5". A value other than 1 is echoed in `ss_query`'s request echo (the C ABI and Dart's `SearchRequestEcho`; `search_knowledge` on RPC, HTTP and MCP and the command line's `--json` have no request echo). | new | UC-006, UC-002 |
| FR-44 | `collapse` (`none`, the default, or `exact`; a JSON null is the default) on the same interfaces (`--collapse none\|exact`, Dart `Collapse`). `exact`: results are walked in rank order and a result whose passage equals one already kept under the whitespace rule (each run of tab, LF, VT, FF, CR and space becomes one space; leading and trailing runs removed; nothing else) is left out. Every result then carries `also_in`: the other chunks in the request's scope (roots, labels, path prefix: the test that admits a candidate) with the same passage, as `{root_id, path, start_line, end_line}`, ordered by root id, path (bytes), first line, last line, at most 20, and `also_in_more` (the rest) when there were more; `[]` when none. A chunk outside the scope is never listed or counted. With one channel (lexical mode, or no query vector) the engine fetches again with the depth doubled until `top_k` distinct passages are kept or the matches run out; with a query vector it stays within `candidate_k`. Any other value (`near` included) is refused: "collapse must be none or exact". `exact` is echoed in `ss_query`'s request echo only. **What takes part (Rework 1, ruling R1):** `collapse` is about passages that matched the query's text. Under `filename` it is accepted and has no effect (no result changes, no `also_in`). Under `both` and `content`, a result found by its file name or title alone (no match in its text) is never collapsed into another result and never listed in `also_in`, and its own `also_in` is `[]`: two files with different names that open with the same section stay two results. Under one ranking channel (lexical, or no query vector) a copy is therefore always a chunk whose text matched the query, in the request's scope (equal passages hold the same words). With a query vector a result the vector channel ranked takes part too, and its copies (in scope) need not match either channel. **How copies are found (rulings R2, R3):** a chunk's scope is tested before its text is read; each chunk in scope is then looked up once among the kept passages (its first normalised bytes, then both ends, then a hash of its normalised text, then a byte comparison on a hash match), never once per kept result. | new | UC-006, UC-007, UC-002 |
| FR-45 | With both fields set, collapse runs first, then per file: a kept file's extra chunks follow it, and an extra chunk equal to a result already listed is left out (it is in that result's `also_in`). | new | UC-006 |

## 4. Non-functional impact

| ID | Requirement / impact | Target or constraint |
|---|---|---|
| NFR-21 | With neither field sent, or both at their defaults, every answer on every interface is byte for byte `main`'s, and no index byte changes. The cost of a field at its default is judged by the timing rule of 2026-11-17; the cost of a set field is measured and stated, not bounded. | With neither field sent, timed on 23 Dec 2026 against `main` on a Mac (two 10,400-file corpora, 210 requests, 40 pairs, repeated): not slower for the whole set, `content`, `both` or `filename` (S6-T27 Report, "brought up to main"; one run of the `content` set on term-heavy text read +0.31 % and its repeat held zero). S6-T27 Report: the three 10k corpora (index folders `cmp`-identical; `query`, `evidence`, `serve`, `mcp`, `search` outputs identical), the judged set (724 raw outputs identical; the scorer's output differs in the binary's digest only), the usage scenarios, J2 (engine and reference), `capture_query_outputs.py --filename-fields` and `capture_find_pages.py` (identical). |
| Latency (set field) | `per_file` adds up to 0.1 ms a query under `both` on the 10k corpora. `collapse = exact` visits every chunk once: it tests the chunk's scope, then looks it up among the kept passages by its first bytes, both ends and, only when those match, a hash and a byte comparison (no key is stored: none may be added to the index under NFR-21; Rework 1, ruling R3). **The cost is a rate, not a bound** (Rework 2, ruling S1; sizing runs, not timing evidence, the verifier's and the builder's): it grows with the bytes of in-scope text that share a kept passage's first and last 15 normalised bytes, each such chunk hashed whole (about 1.7 to 3.4 ms a MB), and with the bytes of copies, each hashed and then compared (about 11 to 17 ms a MB of copies); it is larger at `top_k` 100 than at 10 on long chunks. Examples, not a worst case: about 0.8 to 1.0 ms a query on the 10k corpora; 10,000 distinct 1.5 KB chunks with the same ends and no copy, about 26 ms; 1,000 copies of one 64 KB line, about 0.9 to 1.1 s; 10,000 copies of one short note, about 18 to 23 ms under `content` and 60 to 64 ms under `both`, most of that `main`'s merge rounds as the fetch deepens (not changed here). On the head brought up to `main` (23 Dec 2026, sizing runs, awake Mac): `collapse = exact` added about 0.7 ms a `content` query (median) on the 10k corpora, `per_file` 0.01 ms under `both`; about 8 ms on the 10,000 1.5 KB chunks; about 0.32 s on the 1,000 copies; 0.5 to 0.7 ms a MB hashed and 3 to 5 ms a MB of copies. | S6-T27 Report, "Costs", "Report (Rework 1)", "Report (Rework 2)" and "Report (brought up to main)". |
| NFR-05 / INV-03 | `also_in` crosses no wall: a copy is listed only when the candidate test admits it, and a chunk's scope is tested before its text is read, so hidden copies change neither the answer nor the work done (texts read, hashed and compared, counted in a test). `collapse`'s cost still grows with the number of chunks, whose scope it tests ([authorization.md](../authorization.md)). | Tests on every interface with a scope or a principal (`tests/test_passages_interfaces.py`, `zig/src/tests/passages_test.zig`, Dart `test/passages_test.dart`). |
| NFR-03 / INV-08 | Deterministic: `also_in` is fully ordered; the extra chunks are ordered by body score, then reading order (first line, last line), then chunk id, in the engine and the reference alike. | Same tests. |
| NFR-01 / INV-06 | No dependency added. | Zig and Python standard libraries. |

## 5. Contracts touched (CON)

- `contracts/tools/search_knowledge.request.schema.json` and `contracts/tool-request.schema.json`: `per_file`,
  `collapse` (optional, nullable). `contracts/tools/search_knowledge.result.schema.json` and
  `contracts/search-tool.schema.json` (CON-01): in each result `same_file_rank`, `also_in`, `also_in_more`
  (optional); CON-01's request echo `per_file` and `collapse`.
- C header: a "Contract 2.13.0" paragraph, `ss_query`'s options and result comments; no declaration changes.
- Backward compatibility: contracts 2.12.0 → **2.13.0** and Dart 0.13.25 → **0.14.0** (numbered when the branch was brought up to `main`, 23 Dec 2026, and again onto 0.13.25, 24 Dec 2026), minor steps (additive
  optional fields; `CONTRIBUTING.md`). A caller that sends neither field gets the same bytes; the new result fields
  are written last in each result, so no existing key moves. No index format change and no rebuild.

## 6. Invariant compliance (INV)

- INV-01 retrieval≠generation: complies; passages are cited, not merged or rewritten.
- INV-02 stable identity and citation: complies; every kept result keeps its chunk id and citation, and each copy
  is cited by root, path and lines.
- INV-03 pre-rank authorization: complies; copies are found among the chunks the candidate test admits.
- INV-06 dependency-free base: complies.
- INV-07 versioned formats: complies; nothing stored.
- INV-08 deterministic ordering: complies (§4). The engine and the Python reference break `content` ties
  differently (document index against chunk id) on `main` already; with `collapse`, a tie between copies decides
  which copy is kept, so on those requests the two keep different copies of the same family (S6-T27 Report).
- INV-09 complexity earned by measurement: the note's measurements (crowding, the two-passages kind) motivate
  both fields; their effect is measured in the Report.
- INV-11: N/A.

## 7. Register updates (fill when consolidating — step 4)

- Capability catalog row (CAP-26): added.
- FR/NFR index rows added: FR-43, FR-44, FR-45, NFR-21.
- Contracts rows added: none (CON-01, CON-02 change additively).

## 8. Conflict check (step 5 — required)

No conflicts found against the current register as of `fc8058c`. One tension within the task's ruling 3 is a
decision, not a register conflict: with a query vector the fetch stays within `candidate_k` (a deeper fetch would
reorder the fused list), so copies can fill the depth and fewer than `top_k` come back (§11).

## 8b. Dependencies

- CAP-16 (`both` and `filename`, the file-name channel), CAP-19 (roots, labels, scope), CAP-22 (the request echo).
- No acceptance criterion depends on an unbuilt capability. `collapse = near` is not built (H5-Q3; the note's
  section 5 holds its measurement).

## 9. Acceptance gate (step 6 — decidable before building)

The task's ruling 8, on the judged set (`fixtures/text-search/judgments.json`, 181 questions, `top_k` 10, the
scorer `scripts/text_search_score.py`):

- `per_file = 3`: the two-passages kind answered completely rises from 0 of 11 to at least 8, and no other kind
  loses a complete answer. Measured: `both`/query 0 → 8, `both`/typed 0 → 7 (span-02, 03, 07, 09 not complete);
  lost: `both`/query number-12 and syn-03, `both`/typed cur-05, name-06 and syn-03 (total complete 127 → 136 and
  109 → 119). **Not met in full**: reported, not tuned.
- `collapse = exact`: no complete answer lost (none lost, counting a part as held when cited or named in
  `also_in`; `content`/query gains syn-03), and the distinct files in the first ten rise on the questions the note
  found crowded. Measured (crowded questions, index surface): `both`/query 99 → 88, `both`/typed 93 → 92,
  `content`/query 81 → 82, `content`/typed 77 → 79. **Not met under `both`**: when copies leave, the lists run out
  of other matching files, so the first ten holds fewer results.
- Both set (`per_file = 3` and `collapse = exact`), crowded `both` lists: distinct files in the first ten 99 → 75
  (query words) and 93 → 80 (typed).
- Re-measured after Rework 1 (rulings R1 and R6, 30 Nov 2026): every number above is unchanged. At `top_k` 15 and
  20 (the verifier's measurement, repeated): `per_file = 3` gives `both`/typed 124 and 128 complete against the
  defaults' 111 and 116, `both`/query 139 and 139 against 128 and 128; at 20 it loses syn-06 and table-06 typed.
- Security / isolation: `also_in` in scope only, tested on every interface with a scope or a principal.
- Performance: NFR-21; timed on 23 Dec 2026 (S6-T27 ruling U6). On 24 Dec 2026, against `main` at 0.13.25 with neither
  field sent (a Mac, two 10,200-file corpora, 60 pairs), `content` read +0.27 % and +0.29 % in the builder's run and
  +0.21 % and -0.09 % in the tester's, on the natural and the term-heavy corpus; zero is inside every `content`
  interval (S6-T27, the Report of the refresh and "Test, after the refresh"). The acceptance figures above are
  unchanged on the head brought up to `main` (the judged set's outputs run again).

## 10. Evidence plan (step 8)

- Tests: `zig/src/core/passages.zig` (the whitespace rule, copies in scope, ordered, capped),
  `zig/src/tests/passages_test.zig`, `zig/tests/abi_test.c`, `tests/test_passages_interfaces.py` (one table of
  requests over the C interface, `serve`, HTTP, MCP, the command line and the reference),
  `bindings/dart/search_simpli/test/passages_test.dart`.
- `PROJECT-STATE.md` and `docs/journey/03-next.md` updated.
- Surfaces added on `main` since (U2): `profile` and `folder_profile` refuse both fields; a waiting file is never a
  result nor in `also_in`; a running server names a newly published copy (`tests/test_passages_interfaces.py`).
- Status advances to Verified with the tester's pass; to Validated with use on real folders.

## 11. Open decisions

- Decision: with a query vector, fetch past `candidate_k` (reordering the fused list) or keep within it (built).
  Owner: the maintainer. Evidence: the Report's hybrid test (2 copies in depth 2 give 1 result).
- Decision (Rework 1, ruling R3, settled): `collapse` looks each chunk up once among the kept passages, with no
  key stored in the index. Its cost still grows with the number of chunks; whether a per-chunk key should remove
  that is the maintainer's. Evidence: the Report's Rework 1 costs.
- Kept as built, documented (ruling R10): with a query vector the fetch stays within `candidate_k`; the engine and
  the reference break `content` ties differently (on `main` already), which decides the kept copy of a tie.
- Decision: new defaults (`per_file` above 1, `collapse = exact`) are a later task. Owner: the maintainer.
- For the maintainer, not changed in S6-T27 (Rework 2, ruling S6; the task's "Rulings after the second Verdict"):
  - A copy is read twice (hashed, then compared). The verifier's view: compare directly when exactly one kept
    passage shares a chunk's ends, which would save about a third on folders that are all copies.
  - The cost stays linear in in-scope bytes (a rate, not a bound; section 4's latency row) unless a key is stored
    in the index (NFR-21).
  - The hash is Wyhash with a fixed seed (F15): a crafted folder can bring back Part 2's cost, never a wrong
    answer (a byte comparison decides every copy).
  - With a query vector the fetch stays within `candidate_k`; the `content` tie order (above).
  - The acceptance shortfalls (the Report's acceptance table: `per_file = 3` answers 8 of 11 and 7 of 11; the
    distinct files in the first ten under `both` fell).
  - A Debug `zig build lib` fails to link the iOS library, on `main` too (`fc8058c`); filed in
    [03-next](../journey/03-next.md), "Open loose end".
- Decision: `collapse = near` (H5-Q3). Owner: the maintainer. Evidence: the note's section 5.

## 12. Maintainer approval (step 6b — required before build)

- Approver: pending (the orchestrator filed the task under the maintainer's direction of 22 Nov 2026, text first).
- Date: —
- Commit: —
- Status: Pending approval
