# CAP-22 — Query warnings under every search field

Status: Implemented (S6-T5), merged on the maintainer's decision of 17 Nov 2026 · built by [S6-T5](../tasks/S6-T5.md) (objective 3, item G of the [objective plan](../plans/2026-11-16-objective-plan.md)). FR-42 Implemented by [S6-T26](../tasks/S6-T26.md) on `task/S6-T26`, awaiting verification and merge. Not Validated

The number: CAP-21 was free on `main` at `1c15b19`, but the S6-T6 draft
(`task/S6-T6`, since merged as `02e20f8`) claimed it, with the next four
functional requirement numbers and the next non-functional one, so this
record takes CAP-22 and FR-31.

## 1. Proposal

- **Problem / what should be possible:** `ss_query`'s `warnings` say why a list
  is empty or poor: a word no file in scope holds (`query_term_unmatched`), a
  misspelling also searched as near words (`query_term_expanded`, fuzzy-v1), a
  word also searched as its other forms (`query_term_grouped`, fold groups).
  Before S6-T5 they were computed under `search_field` `content` only; under
  `both` and `filename` the array was always empty (`filename_response.zig`
  since PR #21), although `both` searches the same groups `content` does. A
  caller of `both` could not tell that a word was missing or that other words
  were searched for it. The schema, the C header and the policy documents
  describe the warnings with no field exception.
- **Who it serves:** agent user (an LLM caller needs to know a word was
  expanded or unmatched, whatever the field: the plan's decision for item G) ·
  human user (an app shows the same hint under every field).
- **HIO tie:** the seam — the report says what the engine did with the words
  the person typed.
- **One-line success notion:** under `both` the warnings are `content`'s, except
  that a word a visible file name holds is not unmatched; under `filename` a
  word no visible file name holds is unmatched; and a word only hidden files
  hold is reported exactly as an absent word.

## 2. Motivating use case(s)

- Primary use case: [`UC-006`](../use-cases/uc-006-directory-filename-search.md)
  (directory content and filename search: `filename` and `both` are its fields).
- Other affected use cases: [`UC-007`](../use-cases/uc-007-family-folders-on-a-phone.md)
  (an app on the phone, through the Dart binding over `ss_query`),
  [`UC-002`](../use-cases/uc-002-codebase-agent.md) (an agent reading the report).

## 3. Functional requirements (new or changed)

| ID | Requirement (testable) | New / changes | Traces to |
|---|---|---|---|
| FR-42 | (S6-T26, [H5 item 6 (a)](../plans/2026-11-22-text-search-implementation-spec.md#6-say-when-the-evidence-is-weak).) Every interface that runs a query gives the `warnings` `ss_query` gives for the same request: the same codes, fields, wording and order, `[]` when there is none. `search_knowledge` on `searchd serve` (stdio and `--http`) and `searchd mcp` (`structuredContent` and the text block) ends its result with the field, under every search field; the command line's `query`, `evidence` and `search` end their `--json` output with it; without `--json` their stdout is unchanged byte for byte and each warning is one line on stderr, `warning: <code>: '<term>': <message>` (or `warning: <code>: <message>`), the term and message cleaned as a path is (S6-T25); exit codes unchanged, also when a warning line cannot be written (it is dropped). A `query_vector` the request passes and the query does not use is `vector_ignored`. The Python reference (`context_envelope`, `KnowledgeTools`) gives the term warnings (`query_term_unmatched`, `query_term_expanded`, `query_term_grouped`, `query_empty_after_analysis`); it takes no caller's vector, so never `vector_ignored` or `candidate_depth_cut`. Results, order and scores unchanged on every interface; no warning code added. | new | UC-002, UC-006, UC-007 |
| FR-31 | `ss_query` computes `warnings` under `search_field` `both` and `filename`. Under `both` they are the warnings `content` gives for the same request (codes, order, messages, `expansions` and `members`), except that a word is `query_term_unmatched` only when neither a chunk in scope nor a visible file name holds it; its `query_term_expanded` and `query_term_grouped` report exactly the groups `both` searched. Under `filename` the only term warning is `query_term_unmatched`, for a word no visible file name holds. A word only hidden files or names hold gets warnings identical, byte for byte, to an absent word's. `content` answers are unchanged on every surface; no request field, warning code or result field is added. | new | UC-006, UC-007, UC-002 |

**The rule, in full.**

- *The terms* are `content`'s: each distinct analysed query term once, at its
  first occurrence, in query order, spelled as the query analyses it
  (lowercased under `ascii-alnum-v1`, NFC and case-folded under
  `analyzer-v2`), never as the index spells it.
- *A visible file name* is a file's name as the file-name channel searches it
  (the stem, `filename-field-v1`), for a file in scope: the request's roots,
  path prefix and labels, the same test the channel applies before it ranks.
  A word only a file's **folder** names hold is not a file name: under `both`
  it stays unmatched, as it is under `content`. This is a known limit
  (orchestrator's ruling 3 on the S6-T5 Report); whether path components
  should count is asked in `docs/journey/03-next.md`.
- *`both`.* Unmatched: no chunk in scope holds the word (the test `content`
  makes) and no visible file name holds it. Expanded and grouped: the fuzzy-v1
  and fold groups `both` built for its body and title parts, which are
  `content`'s groups for the same request (`Engine.bothGroups`). An expanded
  word is always unmatched: fuzzy-v1 expands only a word no chunk in scope and
  no visible title holds, so no visible file name holds it.
- *`filename`.* The file-name channel searches each word as typed and nothing
  else: it is never expanded (fuzzy-v1 runs on the body and title parts only,
  `docs/fuzzy-v1.md`) and never grouped (the fold groups apply to the lexical
  channel under `content` and `both`, `docs/fold-groups-v1.md`). So **no
  `query_term_expanded` and no `query_term_grouped` can appear under
  `filename`**: reporting one would name words that were not searched.
- *The other codes.* Under `filename` the only *term* warning is
  `query_term_unmatched`; `query_empty_after_analysis` (a query with no
  searchable term) and `vector_ignored` (a vector passed to a lexical request;
  `both` and `filename` are lexical only) remain, under `both` and `filename`
  alike, from the same state as under `content` (orchestrator's ruling 2 on the
  S6-T5 Report).
  `candidate_depth_cut` cannot occur (lexical, and `ss_query` refuses
  `candidate_k < top_k`).
- *Order and wording* are `report.zig`'s, written by the same code as under
  `content`.

## 4. Non-functional impact

| ID | Requirement / impact | Target or constraint |
|---|---|---|
| NFR-05 / INV-03 | The warnings cross the label wall exactly as `content`'s: a word only a hidden chunk, file or file name holds gives an absent word's bytes. | `zig/src/interfaces/field_warnings_test.zig` compares hidden and absent pairs (labels, roots, path prefix) under `both` and `filename`. |
| NFR-03 | Deterministic: the order is the query's. | Same writer as `content`. |
| Latency | `both` and `filename` pay for the trace: per distinct query term one lookup in the content index (`both`) or the file-name dictionary, with a scan of that name's postings to the first visible file, plus the warning objects; `content` pays nothing. Measured inside `ss_query` with clocks: 0.1 to 0.5 µs per request on the three 10k corpora (S6-T5 rework). **Correction after the first Verdict:** the first head also changed how the unchanged BM25 walks were compiled (the scoring took the tokens as a parameter), which cost several µs on requests whose words every file name holds; the rework restores `main`'s scoring source. Not predicted: where a build places the unchanged scoring loops. Two builds that differ only in whether the trace is filled moved the large `both`/`filename` cells (0.25 to 0.8 ms) by −20 to +7 µs; that is not a cost of the warnings, and this document does not predict it. | Stated in advance and measured by S6-T4's five-run rule ([S6-T5](../tasks/S6-T5.md) Report and rework report). No threshold as a test (ROLES). |
| NFR-01 / INV-06 | No dependency added. | Zig standard library only. |

## 5. Contracts touched (CON)

- New or changed schemas under `contracts/`: none. CON-01's `warnings` text
  describes the warnings with no field exception and is untouched. The C
  header gains, as every earlier version did, a "Contract 2.8.0" comment
  paragraph and the `ss_version` example "2.8.0": comments only, no
  declaration changed (orchestrator's ruling 1 on the S6-T5 Report; ruling 5
  forbade a new field, not a comment). This record, the Dart CHANGELOG and the
  policy documents carry the same note.
- Backward-compatibility plan: contracts 2.7.0 → **2.8.0** and Dart 0.8.0 →
  **0.9.0**, the rule of every earlier observable change of `ss_query`'s output
  (S5-T2 to S5-T8): a minor contract version, and a minor Dart version because
  the package accepts exactly its own contract version. Additive: a caller that
  ignored an empty array under `both`/`filename` sees entries it already knows
  how to read (no new code). No index format change and no rebuild.
- FR-42 (S6-T26): no schema gains, loses or moves a field.
  `contracts/tools/search_knowledge.result.schema.json` already listed
  `warnings` as optional with the item shape `ss_query` writes; CON-01's
  (`contracts/search-tool.schema.json`) `warnings` description said "ss_query
  only … absent from JSON-RPC search_knowledge results" and is corrected as
  text. The C header gains one comment sentence. Contracts stay **2.10.0** and
  Dart **0.12.0**, and the library's bytes are unchanged (`cmp`, S6-T26
  Report): the precedent is S3-T6, which added fields to `searchd`'s own
  `search_knowledge` result with no step. The other reading (a schema text
  change is a contract change: 2.11.0, Dart 0.13.0, a library rebuild and a
  timing run) is the maintainer's to take.

## 6. Invariant compliance (INV)

- INV-01 retrieval≠generation: complies; the warnings describe the retrieval.
- INV-03 pre-rank authorization: complies; hidden and absent are identical
  (the label-wall test), and visibility is the channel's own pre-rank test.
- INV-06 dependency-free base: complies.
- INV-07 versioned/checksummed formats: complies; nothing stored.
- INV-08 deterministic ordering: complies; query order.
- INV-09 complexity earned by measurement: complies; the trace exists already
  and is filled only for `ss_query`; the cost is measured.
- INV-11: N/A.

## 7. Register updates (fill when consolidating — step 4)

- Capability catalog row (CAP-22): added.
- FR/NFR index rows added: FR-31 (and its row in the specification's
  proposed-requirements appendix); FR-42 (S6-T26), likewise. No NFR row.
- Contracts rows added: none.

## 8. Conflict check (step 5 — required)

No conflicts found against the current register as of `1c15b19` (S6-T5 base).
The tension considered: a warning computed from file names could tell a caller
that a hidden file's name holds a word (INV-03, CFT-18); visibility is decided
by the same roots, prefix and labels test the channel ranks with, and a test
holds hidden and absent words to identical bytes, so it is not a conflict.

## 8b. Dependencies

- Capabilities/datasets this one depends on: CAP-16 (the file-name channel),
  the title field (S5-T2), fuzzy-v1 (S5-T3), the fold groups (S5-T4 to S5-T8),
  the query report (S2-T4).
- Is any acceptance criterion dependent on an unbuilt capability? No.

## 9. Acceptance gate (step 6 — decidable before building)

- Primary metric: the tests of FR-31 (`zig/src/interfaces/field_warnings_test.zig`, the
  Dart `contract 2.8.0` group) · baseline `main` `1c15b19` (always `[]`) ·
  tolerance zero.
- Citation-support behavior: unchanged.
- Unanswerable / negative behavior: an absent word is `query_term_unmatched`
  under both fields; a hidden word is reported identically.
- Freshness target: N/A (per request).
- Performance / scale target: S6-T4's five-run rule on the three 10k corpora
  under `content`, `both` and `filename`; a `both`/`filename` cell may exceed
  it only by a cost predicted before measuring; a `content` cell may not.
- Security / isolation tests: the hidden/absent pairs.
- Judged fixture / benchmark artifact: `content` answers byte-identical on the
  captured-answers comparison (`scripts/capture_query_outputs.py`) and J2
  clean without re-recording.
- `pending` criteria: none.

## 10. Evidence plan (step 8)

- Tests to add: `zig/src/interfaces/field_warnings_test.zig` (6 tests), a Dart group of 2
  tests, four plants (S6-T5 Report). FR-42 (S6-T26):
  `tests/test_query_warnings_interfaces.py` (one real-process test per
  interface and the parity test against `ss_query`) and
  `bindings/dart/search_simpli/test/interface_warnings_test.dart` (the same
  table through the binding).
- `EXPERIMENTS.md` entry planned: none; the cost is in the S6-T5 Report.
- `PROJECT-STATE.md` update: contracts 2.8.0, Dart 0.9.0.
- How status advances: Implemented on fixtures; verified by the S6-T5
  verifier; Validated is not claimed.

## 11. Open decisions

- Known limit, not an open decision (ruling 3 on the S6-T5 Report): a word
  only a visible file's folder names hold (the title field, not the file-name
  channel) is unmatched under `content` and stays so under `both`. Whether
  path components should count is a 03-next row. Evidence needed: a J2 row
  where a folder name answers the query.
- ~~No Python parity test (ruling 4 on the S6-T5 Report): the Python reference
  gives no warnings in any field, so the engine is tested against written
  expectations (`zig/src/interfaces/field_warnings_test.zig`, the Dart `contract 2.8.0`
  group), and the captured-answers comparison holds `both` to the engine's own
  `content` output.~~ Revisited by S6-T26 (ruling 5): the reference now gives
  the term warnings (`core.query_warnings`), and
  `tests/test_query_warnings_interfaces.py` holds it, with every other
  interface, to `ss_query`'s warnings over one table. It does not give
  `vector_ignored` or `candidate_depth_cut` (it takes no caller's vector).

## 12. Maintainer approval (step 6b — required before build)

- Approver: approved by the orchestrator under the maintainer's instruction of
  16 Nov 2026 (see the [plan](../plans/2026-11-16-objective-plan.md)); the
  maintainer may overrule.
- Date: 2026-11-16.
- Commit: S6-T5 task file on `main` at `1c15b19`.
- Status: Approved (orchestrator, under instruction); not Validated.
