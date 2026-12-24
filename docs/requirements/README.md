# Requirements register

The **single consolidated view of every requirement in Search Simpli.** Its job is
to let a person or an agent see all requirements in one place, trace each one to
the capability and use case that motivates it, and — most importantly — **surface
conflicts between requirements before anything is built.**

This register does not replace the detailed documents; it *indexes and reconciles*
them:

| Document | Role | Authority |
|---|---|---|
| [`docs/recreation/specification.md`](../recreation/specification.md) | Detailed functional/non-functional behavior | Authoritative for **behavior detail** |
| [`contracts/`](../../contracts/) | Cross-process JSON payloads | Authoritative for **wire contracts** |
| [`docs/use-cases/`](../use-cases/README.md) | Scenarios (actor, corpus, acceptance) | Authoritative for **why a requirement exists** |
| **This register** | Consolidated index + conflict ledger | Authoritative for **which requirements exist and how they relate** |
| [`docs/capability-process.md`](../capability-process.md) | How a new capability enters all of the above | Authoritative for **process** |

When the register and a detail document disagree, that disagreement is itself a
**conflict** (log it below) — the register is where such disagreements are made
visible and resolved, not silently tolerated.

## How to use it

- **Adding a capability?** Follow [the capability process](../capability-process.md).
  It ends by updating this register.
- **Checking for conflicts?** Read the [invariants](#invariants-inv) and the
  [functional](#functional-requirements-fr) / [non-functional](#non-functional-requirements-nfr)
  indexes, then record anything that clashes in the [conflict register](#conflict-register-cft).
- **Tracing a requirement?** Every FR/NFR row links to its capability and use
  case; every capability links to its requirements.

## ID scheme

| Prefix | Entity | Source of truth |
|---|---|---|
| `CAP-NN` | Capability — a coherent unit of functionality | This register |
| `UC-NNN` | Use case — a scenario that motivates capabilities | `docs/use-cases/` |
| `FR-NN` | Functional requirement | `docs/recreation/specification.md` §2 |
| `NFR-NN` | Non-functional requirement | `docs/recreation/specification.md` §3 |
| `INV-NN` | Invariant — a non-negotiable principle | This register |
| `CON-NN` | Contract — a versioned cross-process schema | `contracts/` |
| `CFT-NN` | Conflict — a recorded tension between requirements | This register |

IDs are **stable and never recycled.** A removed requirement is marked
*withdrawn*, not deleted, so traceability survives.

## Status vocabulary

Requirement/capability lifecycle (aligned with the use-case library):

- **Proposed** — shaped, has acceptance criteria, not started.
- **Diagnostic** — exercised only with authored/synthetic fixtures.
- **Validated** — evaluated against representative user-derived judgments.
- **Operational** — reliability, security, freshness, performance targets also met.
- **Blocked** — a named decision or capability prevents progress.
- **Standing** — a continuously-enforced process rule, not a lifecycle item (e.g. NFR-07/08).
- **Withdrawn** — retired; ID retained for traceability.

Evidence tag (orthogonal, per the project's evidence rule): each claim is
*implemented*, *observed*, *hypothesis*, or *future option*.

A status cell is written `Lifecycle · evidence` (e.g. `Operational · implemented`,
`Proposed · future`). The **allowed status tokens** are exactly the lifecycle
words above plus the evidence tag `implemented`; anything else (e.g. "Validated-lite")
is invalid and is rejected by the [register validator](#change-control).

## Invariants (INV)

Non-negotiable. Every capability must comply; a capability that appears to
require breaking one of these must be resolved as a conflict, not merged.

| ID | Invariant | Source |
|---|---|---|
| INV-01 | Retrieval and generation stay separate; search finds/cites evidence, it does not become the source of truth. | recreation principles |
| INV-02 | Every returned passage carries stable identity and a source citation. | recreation principles |
| INV-03 | Authorization filters both lexical and semantic channels **before** ranks/fusion, and gates read/list. | FR-08, NFR-05 |
| INV-04 | Embedding model identity, dimensions, normalization, and chunker identity are index data; re-embedding is a migration. | architecture |
| INV-05 | Exact vector scan stays the correctness oracle if approximate search is added. | recreation principles |
| INV-06 | Base local mode runs without third-party packages. | NFR-01 |
| INV-07 | Persistent formats are versioned, bounded, checksummed, with explicit backward compatibility. | NFR-02 |
| INV-08 | Result ordering is deterministic for equal scores. | NFR-03 |
| INV-09 | Complexity is earned by measurement (before/after benchmark + rollback), not added in anticipation. | roadmap, recreation principles |
| INV-10 | Tests must actually execute; documentation distinguishes implemented/observed/hypothesis/future. | NFR-07, NFR-08 |
| INV-11 | Learning/adaptation tunes ranking, never truth; no learned change ships that regresses the versioned holdout gate beyond thresholds. | `docs/learning-loop.md` |

## Capability catalog (CAP)

| ID | Capability | Use cases | Key requirements | Status / evidence |
|---|---|---|---|---|
| CAP-01 | Local file indexing & chunking | UC-001, UC-002 | FR-01, FR-02 | Operational · implemented |
| CAP-02 | Lexical retrieval (BM25) | UC-001, UC-002 | FR-03 | Diagnostic · implemented |
| CAP-03 | Semantic retrieval (none/hash/PPMI/neural) | UC-001, UC-002 | FR-04 | Diagnostic / implemented |
| CAP-04 | Hybrid fusion (RRF) | UC-001, UC-002 | FR-05 | Diagnostic / implemented |
| CAP-05 | Cited evidence envelope | UC-001, UC-002, UC-003 | FR-06 | Implemented |
| CAP-06 | Agent/LLM tool surface (search/read/list/status) | UC-002, UC-003 | FR-07 | Implemented |
| CAP-07 | Pre-retrieval authorization | UC-003 | FR-08 | Diagnostic / implemented (static labels) |
| CAP-08 | Incremental preparation | UC-001, UC-002 | FR-09 | Implemented |
| CAP-09 | Python→Zig interchange | UC-002 | FR-10 | Implemented |
| CAP-10 | Durable Zig snapshot engine | UC-002, UC-003 | FR-11 | Implemented |
| CAP-11 | [Evaluation & benchmarks](cap-11-evaluation-benchmarks.md) | all, UC-005 | FR-12 | Diagnostic / graded smoke gate implemented; E-01A judgment packs proposed |
| CAP-12 | Adaptive learning loop | UC-001, UC-003 | (new FRs on intake) | Proposed / future — board L-01…L-05 |
| CAP-13 | [MCP tool adapter](cap-13-mcp-adapter.md) | UC-004, UC-002, UC-003 | FR-13, NFR-09 | Diagnostic · implemented — realized by S3-T6 (`searchd mcp`, CAP-19 FR-24); board I-01 done |
| CAP-14 | [Trust-calibration signal](cap-14-trust-calibration.md) | UC-001, UC-002, UC-003 | FR-14 | Proposed / future — board S-01, E-02 |
| CAP-15 | [Structure-aware code chunking](cap-15-structure-aware-chunking.md) | UC-002 | FR-15 | Proposed / future |
| CAP-16 | [Directory filename retrieval](cap-16-directory-filename-search.md) | UC-006, UC-001, UC-002, UC-003 | FR-16 | Diagnostic · implemented (PR #21, integrated by S4-T2: [task](../tasks/S4-T2.md)) |
| CAP-19 | [Folder knowledge: exact finding, structure, roots, host-fed changes, tools, MCP](cap-19-folder-knowledge.md) | UC-007, UC-001, UC-004 | FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-25, NFR-10, NFR-11, NFR-12, NFR-13, NFR-14 | Diagnostic · implemented (S3-T1 to S3-T7, 2026-10-31; [plan](../plans/folder-knowledge-plan.md); NFR-13 Diagnostic · implemented by S4-T1's 64 MiB arena-cap test) |
| CAP-20 | [Direct folder search: a query over a folder with no index directory](cap-20-direct-folder-search.md) | UC-006, UC-001, UC-002 | FR-26, NFR-15 | Implemented and verified (S6-T2: [task](../tasks/S6-T2.md), merged as `06f8c2e`; approved by the orchestrator under the maintainer's instruction of 16 Nov 2026; not Validated) |
| CAP-21 | [Host-supplied vectors for a `searchd`-built index](cap-21-host-supplied-vectors.md) | UC-001, UC-007, UC-002 | FR-27, FR-28, FR-29, FR-30, NFR-16 | Proposed (S6-T6: [task](../tasks/S6-T6.md); pending maintainer approval; blocked on a J2 semantic slice, CFT-24) |
| CAP-22 | [Query warnings under every search field](cap-22-field-warnings.md) | UC-006, UC-007, UC-002 | FR-31, FR-42 | Implemented (S6-T5: [task](../tasks/S6-T5.md); merged on the maintainer's decision of 17 Nov 2026; approved by the orchestrator under the maintainer's instruction of 16 Nov 2026; FR-42 by S6-T26: [task](../tasks/S6-T26.md), on `task/S6-T26`, verified PASS with findings, rework 1 done, awaiting a second pass and merge; not Validated) |
| CAP-23 | [The command line keeps two generations by default](cap-23-cli-generation-retention.md) | UC-001, UC-006, UC-002 | FR-32, FR-33, NFR-17 | Proposed (S6-T11, 03-next D2-5; pending maintainer approval and answers to its open questions Q1–Q6) |
| CAP-24 | [Which files are text: a walk reads a file when its bytes are text](cap-24-which-files-are-text.md) | UC-001, UC-007, UC-006, UC-002 | FR-34, FR-35, FR-36, NFR-18 | Implemented (S6-T23 Part 2: [task](../tasks/S6-T23.md), on `task/S6-T23`, awaiting verification and merge; accepted under the maintainer's direction of 22 Nov 2026, text first, plan step H2; recorded for his review; not Validated) |
| CAP-25 | [Pattern search: `scan`, exact strings and a small pattern language, line by line](cap-25-pattern-search.md) | UC-001, UC-002, UC-004, UC-007 | FR-37, FR-38, FR-39, FR-40, FR-41, NFR-19, NFR-20 | Implemented (S6-T24 Part 2: [task](../tasks/S6-T24.md), [ADR 0006](../decisions/0006-pattern-search.md), on `task/S6-T24`, awaiting timing, verification and merge; accepted under the maintainer's direction of 22 and 23 Nov 2026, plan step H3; recorded for his review; not Validated) |
| CAP-26 | [More than one passage per file, and exact copies collapse](cap-26-passages.md) | UC-006, UC-007, UC-002 | FR-43, FR-44, FR-45, NFR-21 | Implemented (S6-T27 Part 2: [task](../tasks/S6-T27.md), [note](../tasks/S6-T27-note.md), on `task/S6-T27`, brought up to `main` and timed on 23 Dec 2026, awaiting its tester and merge; filed under the maintainer's direction of 22 Nov 2026, text first, plan step H5 items 1 and 3; recorded for his review; not Validated) |
| CAP-27 | [A profile per file: what each file holds, stored or computed](cap-27-a-profile-per-file.md) | UC-001, UC-004, UC-007 | FR-46, FR-47, FR-48, FR-49, FR-50, NFR-22, NFR-23, NFR-24 | Implemented (S6-T28 Part 2: [task](../tasks/S6-T28.md), [ADR 0007](../decisions/0007-a-profile-per-file.md), on `task/S6-T28`, the note's 2a only, verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`; accepted by the orchestrator's rulings P1 to P14 of 30 Nov 2026, recorded for the maintainer's review; not Validated) |
| CAP-28 | [An update that changes nothing writes nothing](cap-28-an-update-that-changes-nothing-writes-nothing.md) | UC-007, UC-001, UC-004 | FR-51, FR-52, FR-53, FR-54, FR-55, FR-56, FR-57, FR-58, NFR-25, NFR-26 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |

New capabilities append here as `CAP-17`, `CAP-18`, … via the process, each with
a filled spec (see the three above as worked examples).

### Sub-records

A follow-on tranche of an existing capability gets its own record rather than a
new `CAP` id. Sub-records are listed here for discoverability and are validated
exactly like catalog-linked specs — the
[validator](../../scripts/check_requirements.py) checks **every**
`docs/requirements/cap-*.md`, so a record cannot escape validation by not being
linked from the catalog above.

| Record | Extends | Status |
|---|---|---|
| [CAP-11 / E-01A — real-folder judgment packs](cap-11-e01a-judgment-packs.md) | CAP-11 / FR-12 | Proposed · pending step-6b approval, not build-ready |
| [CAP-11 / E-02 — negative-query evaluation](cap-11-e02-negative-evaluation.md) | CAP-11 / FR-12 | Proposed · SQ-01 design, pending step-6b approval before SQ-02 |

## Functional requirements (FR)

Canonical text for **accepted/implemented** requirements lives in
[specification.md §2](../recreation/specification.md). A **proposed** requirement
(e.g. FR-13/14/15) lives in its capability spec and in specification.md's
[proposed-requirements appendix](../recreation/specification.md#proposed-requirements-pending-promotion)
until it is built, at which point step 8 promotes its canonical text into §2. This
index adds status and traceability. No requirement exists *only* here.

| ID | Requirement (short) | Capability | Status / evidence |
|---|---|---|---|
| FR-01 | Source discovery (since S6-T23 every file whose bytes are text, FR-34; skips, UTF-8, SHA-256, root-relative path) | CAP-01 | Implemented |
| FR-02 | Chunking & deterministic identity (path, lines, tokens, labels, chunker id) | CAP-01 | Implemented |
| FR-03 | Lexical retrieval (case-insensitive tokenization, corpus BM25) | CAP-02 | Implemented |
| FR-04 | Semantic retrieval (none/hash/cooccurrence/neural; model metadata) | CAP-03 | Implemented (diagnostic) |
| FR-05 | Hybrid ranking (independent ranks, candidate_k, RRF, deterministic ties) | CAP-04 | Implemented |
| FR-06 | Evidence response (chunk id, citation, content, fused + component scores) | CAP-05 | Implemented |
| FR-07 | Tool surface (search_knowledge, read_chunk, list_sources, index_status) | CAP-06 | Implemented |
| FR-08 | Authorization (canonical labels, trusted principal, pre-rank isolation) | CAP-07 | Implemented (static) |
| FR-09 | Incremental preparation (reuse/relabel/delete/embed-changed, fail-closed) | CAP-08 | Implemented |
| FR-10 | Python/Zig interchange (versioned neutral JSON, validated bounds) | CAP-09 | Implemented |
| FR-11 | Durable snapshot (checksummed sections, manifest, atomic publish, writer lock) | CAP-10 | Implemented |
| FR-12 | Evaluation & benchmarks (binary/graded judgments, nDCG + retrieval diagnostics, reproducible profiles, regression gates, machine-readable limits/evidence; E-01A real-folder packs and E-02 negative evaluation proposed) | CAP-11 | Implemented (diagnostic); E-01A/E-02 proposed |
| FR-13 | MCP adapter binds FR-07 operations, injects trusted principal, forbids caller vectors, parity with direct surface | CAP-13 | Diagnostic · implemented (S3-T6: [task](../tasks/S3-T6.md)) |
| FR-14 | First-class retrieval-derived support/confidence signal in the evidence response; low-support flagging; never generative | CAP-14 (changes FR-06) | Proposed |
| FR-15 | Structure-aware chunking on syntactic units for supported languages, deterministic identity, deterministic line-window fallback | CAP-15 (changes FR-02) | Proposed |
| FR-16 | Opt-in filename/combined lexical search, real passage anchors, explicit origin, isolation, deterministic ranking and versioned refresh/migration | CAP-16 | Diagnostic · implemented (PR #21, integrated by S4-T2: [task](../tasks/S4-T2.md); `apply --filename-index` for a fresh index by S5-T11: [task](../tasks/S5-T11.md), CAP-16 §14) |

| FR-17 | Positional phrase/prefix/words finding with original-text offsets | CAP-19 | Diagnostic · implemented (S3-T2: [task](../tasks/S3-T2.md)) |
| FR-18 | Markdown structure and recorded chunker identity | CAP-19 | Diagnostic · implemented (S3-T1: [task](../tasks/S3-T1.md)) |
| FR-19 | Multiple roots with trusted visible-scope authorization/statistics | CAP-19 | Diagnostic · implemented (S3-T3: [task](../tasks/S3-T3.md)) |
| FR-20 | Bounded host-fed changes and atomic generation publication | CAP-19 | Diagnostic · implemented (S3-T3: [task](../tasks/S3-T3.md)) |
| FR-21 | Deterministic rename detection without content deduplication | CAP-19 | Diagnostic · implemented (S3-T3: [task](../tasks/S3-T3.md)) |
| FR-22 | Find, outline, byte-exact source spans and paged files | CAP-19 | Diagnostic · implemented (S3-T1 core, S3-T4 surfaces: [T1](../tasks/S3-T1.md), [T4](../tasks/S3-T4.md)) |
| FR-23 | Versioned shared tool schemas and model skill instructions | CAP-19 | Diagnostic · implemented (S3-T4, S3-T5: [T4](../tasks/S3-T4.md), [T5](../tasks/S3-T5.md)) |
| FR-24 | Opt-in MCP extension with semantic parity and authorized writes | CAP-19 | Diagnostic · implemented (S3-T6: `searchd mcp`; realizes CAP-13; [task](../tasks/S3-T6.md)) |
| FR-25 | Scoped retrieval metadata; empty is not proof of absence | CAP-19 | Diagnostic · implemented (S3-T2, S3-T3, S3-T6: [T2](../tasks/S3-T2.md), [T3](../tasks/S3-T3.md), [T6](../tasks/S3-T6.md)) |
| FR-26 | `searchd search <folder> "<query>"`: answers as `index --filename-index` then `query`/`evidence`, writes nothing | CAP-20 | Implemented and verified (S6-T2: [task](../tasks/S6-T2.md)) |
| FR-27 | A writer-capable host attaches vectors by chunk id under one identity, publishing one generation; `apply` carries vectors and writes the identity | CAP-21 | Proposed (S6-T6) |
| FR-28 | `list_unembedded`: chunks without a vector, paged, generation-bound, within the caller's scope | CAP-21 | Proposed (S6-T6) |
| FR-29 | One embedding identity per generation, named and checked on every query vector and attach; model change is a migration | CAP-21 | Proposed (S6-T6) |
| FR-30 | Hybrid with no query vector answers lexically with a warning; vector coverage reported over the visible scope | CAP-21 | Proposed (S6-T6) |
| FR-31 | `ss_query` warnings under `both` and `filename`: `content`'s, less a word a visible file name holds; hidden reported as absent | CAP-22 | Implemented (S6-T5: [task](../tasks/S6-T5.md), merged on the maintainer's decision of 17 Nov 2026) |
| FR-32 | `searchd index` and `searchd apply` keep two generations unless `--keep-generations N` or `--keep-generations all` says otherwise; C ABI and Dart defaults unchanged | CAP-23 | Proposed (S6-T11) |
| FR-33 | A command-line publish says what retention removed (fields while retention is in effect; one stderr line when files were deleted) | CAP-23 | Proposed (S6-T11) |
| FR-34 | The walk reads a file when its bytes are text (`text-sniff-v1`: name check, skip list of non-text kinds, 8,192-byte sniff); changes FR-01; the Python reference walks the same | CAP-24 | Implemented (S6-T23 Part 2 on `task/S6-T23`; awaiting verification and merge) |
| FR-35 | A walk's report counts not-read files by kind, without paths (`not_read`), on every interface; not in the manifest's `skipped` | CAP-24 | Implemented (S6-T23 Part 2 on `task/S6-T23`; awaiting verification and merge) |
| FR-36 | A walk-built generation records `readable` (`text-sniff-v1`) in the manifest meta; older readers ignore it; an older index takes the newly readable files at its next update | CAP-24 | Implemented (S6-T23 Part 2 on `task/S6-T23`; awaiting verification and merge) |
| FR-37 | `scan`, a read-only line search on every interface (`searchd scan`, `--folder`, `ss_scan`, RPC and MCP `scan`, Dart, the Python reference); hits are lines in root, path, line order | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| FR-38 | The pattern language: literal by default, a regex subset matched per line in linear time, refusals naming the construct; case by the analyser's simple fold, `whole_word`, `\w` without `_`, `\d` Unicode Nd; the reference agrees | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| FR-39 | Two sources, one result: an index's source section (unscannable files counted, `truncated`) and a folder under the walk's text rule (writes nothing; identical hits to an index of it) | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| FR-40 | Paging by `next_cursor`: stale across a publish as `find`; refused for another request; a folder cursor sees adds and removes, not edits; counts sum over pages | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| FR-41 | A time budget (2 s default, up to 30 s): `stopped: "time"` with a cursor strictly ahead; a line that alone outlasts it is refused with `capacity`; no cancel | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| FR-42 | A query's warnings on every interface that runs one: `search_knowledge` on RPC, HTTP and MCP, the command line (`--json`: the field; without it, one stderr line each, stdout unchanged), the Python reference's term warnings; `ss_query`'s codes, fields and order | CAP-22 | Implemented (S6-T26 on `task/S6-T26`; verified PASS with findings, rework 1 done; awaiting a second pass and merge) |
| FR-43 | `per_file` (1–5, default 1) on every interface: under `both` a file gives up to that many chunks after its first result, each at least half its best chunk's body score (ties in reading order), with `same_file_rank`; no effect under `content` and `filename`; outside 1–5 refused | CAP-26 | Implemented (S6-T27 on `task/S6-T27`; verified twice, reworked twice, brought up to `main` and timed on 23 Dec 2026; awaiting its tester and merge) |
| FR-44 | `collapse` (`none` default, `exact`) on every interface: passages that matched the query's text and are equal under the whitespace rule collapse into the best-ranked, which lists its copies in scope in `also_in` (at most 20, ordered) and `also_in_more`; no effect under `filename`; a result found by its name or title alone takes no part (with a query vector a result the vector channel ranked takes part, and its copies need not match either channel); fetch past `candidate_k` with one channel; `near` refused | CAP-26 | Implemented (S6-T27 on `task/S6-T27`; verified twice, reworked twice, brought up to `main` and timed on 23 Dec 2026; awaiting its tester and merge) |
| FR-45 | With both fields set, collapse first, then per file | CAP-26 | Implemented (S6-T27 on `task/S6-T27`; verified twice, reworked twice, brought up to `main` and timed on 23 Dec 2026; awaiting its tester and merge) |
| FR-46 | The record `profile-v1`: kind by the decision list K1–K15, bytes, lines, scripts, title, headings, terms, dates (with `months`), numbers, table, modified time, content hash, exact copies; the rulings' departures listed in CAP-27 §7b | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| FR-47 | `profile`, a read-only operation on every interface (`searchd profile`, `ss_profile`, RPC and MCP, Dart, the Python reference): one file's record over the caller's visible scope; `not_found` as `read_span`; `not_profiled` as a warning | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| FR-48 | `folder_profile`, a read-only operation on every interface: counts by kind, first script and (root, first path component), the date range, the scope's 20 terms and exact copies, over roots ∩ labels ∩ `path_prefix` | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| FR-49 | A stored, optional section `profile-N.hybprf` written by every build and update, bound by a manifest meta key older readers ignore; carried for unchanged files; an index without it computed on request from the source section | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| FR-50 | The walk records each file's modification time in the state section and the stored record; never a change detector; `list_files` still writes `null` | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| FR-51 | The definition: an update changes nothing when the generation it would publish differs from the current one only in its number, the names carrying it and the checksums that follow (the state section's header checksum, the manifest's binding of the state section, the manifest's own checksum, the one-line `INDEX-STATE.json`); anything else (a changed modification time with equal bytes, a rename, a label, a differing option, an older form) is a change | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-52 | An update that changes nothing publishes nothing: no file of the index folder is created, renamed, removed or touched (the lease and the sweep as today), on every update path (`ss_apply_changes`, `ss_index_folder` update, `searchd index --update`, `searchd apply`, `serve` and `mcp` with `--allow-write`, Dart); a kept update prunes nothing | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-53 | One test, in `applyParsed`, after the changes are applied and before anything is merged or numbered; where it cannot tell, it writes | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-54 | The report of an update that kept its generation ends with `"published": false` and is absent from every other report; `generation` is the one current after the call; contracts 2.12.0; Dart `ApplyChangesReport.published` and `IndexFolderReport.published`, `true` when absent; no ABI symbol | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-55 | `serve` and `mcp` reload the index after an `apply_changes` only when it published | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-56 | Every update that changes something publishes the bytes 0.13.15 publishes, section for section; the Python reference keeps its generation the same way | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-57 | FR-49's "written by every build and update" reads "written by every build and every update that publishes" | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| FR-58 | A generation is kept only if the files the write before 0.13.16 checked or replaced pass those checks; a damaged or absent one is a change or the error it was (the file-name catalog and the file-name word section) | CAP-28 | Implemented (S6-T57 on `task/S6-T57`; ruled by the orchestrator under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |

## Non-functional requirements (NFR)

Canonical text for accepted requirements lives in
[specification.md §3](../recreation/specification.md); proposed ones (e.g. NFR-09)
live in the [proposed-requirements appendix](../recreation/specification.md#proposed-requirements-pending-promotion)
until promoted.

| ID | Requirement (short) | Applies to | Status |
|---|---|---|---|
| NFR-01 | Base Python indexing/search runs on 3.11+ without third-party deps | CAP-01..CAP-09, CAP-11 | Implemented |
| NFR-02 | Persistent formats versioned, bounded, checksummed; explicit backcompat | CAP-09, CAP-10 | Implemented |
| NFR-03 | Deterministic ordering for equal scores | CAP-02..CAP-05, CAP-10 | Implemented |
| NFR-04 | Zig query core uses caller-owned bounded workspaces | CAP-10 | Implemented |
| NFR-05 | Forbidden content filtered before ranks, not only from output | CAP-07 | Implemented |
| NFR-06 | Optional neural imports are lazy and fail with concise errors | CAP-03 | Implemented |
| NFR-07 | Every material change backed by tests or a recorded experiment | all | Standing |
| NFR-08 | Docs distinguish implementation, observation, hypothesis, future option | all | Standing |
| NFR-09 | Optional interface adapters (MCP/HTTP) are isolated so the base local mode stays dependency-free | CAP-13 | Diagnostic · implemented (S3-T6: `zig/src/interfaces/mcp.zig`, Zig only; [task](../tasks/S3-T6.md)) |

| NFR-10 | Phrase/words latency and generation-bound paging | CAP-19 | Diagnostic · implemented (S3-T2: [task](../tasks/S3-T2.md)) |
| NFR-11 | Positional segment size budget | CAP-19 | Diagnostic · implemented (S3-T2: [task](../tasks/S3-T2.md)) |
| NFR-12 | Full/incremental indexing time and memory budgets (one-changed-file bound in the shipped build: ReleaseFast since S6-T29, ReleaseSmall from S4-T1 until then) | CAP-19 | Diagnostic · implemented (S3-T3: [task](../tasks/S3-T3.md); S4-T1: [task](../tasks/S4-T1.md)) |
| NFR-13 | Bounded caller-owned workspaces and bounded reads | CAP-19 | Diagnostic · implemented (S4-T1: [task](../tasks/S4-T1.md)) |
| NFR-14 | Dependency-free MCP server and conformance client | CAP-19 | Diagnostic · implemented (S3-T6: `zig/src/interfaces/mcp.zig` Zig only, `tests/mcp_client.py` standard library; [task](../tasks/S3-T6.md)) |
| NFR-15 | Direct search creates no file or directory anywhere; its cost against the index path is measured, not assumed | CAP-20 | Implemented and verified (S6-T2: [task](../tasks/S6-T2.md)) |
| NFR-16 | Vectors in their own versioned section, loaded only by vector queries; lexical answers and memory unchanged; vector costs measured before promotion | CAP-21 | Proposed (S6-T6) |
| NFR-17 | With the command line's defaults at most two complete generations after a publish; deletion confined to the engine's own superseded section files in the index directory | CAP-23 | Proposed (S6-T11) |
| NFR-18 | The sniff costs no extra open for a known-text name and one read of at most 8,192 bytes for any other; the 10k corpora's answers byte-identical and index folders differing only in `MANIFEST` | CAP-24 | Implemented (S6-T23 Part 2 on `task/S6-T23`; awaiting verification and merge) |
| NFR-19 | `scan` matching linear in the line (Pike VM, program ≤ 8,192 instructions, repeats ≤ 255), no allocation per line, one file in memory at a time | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| NFR-20 | Existing answers (ranked, `find`, evidence) byte-identical on the three 10k corpora and the judged set; the 181 judged questions untouched; no index format change | CAP-25 | Implemented (S6-T24 Part 2 on `task/S6-T24`; awaiting timing, verification and merge) |
| NFR-21 | With neither field, or both at their defaults, every answer on every interface byte-identical to the one before and no index byte changed; a set field's cost measured and stated | CAP-26 | Implemented (S6-T27 on `task/S6-T27`; verified twice, reworked twice, brought up to `main` and timed on 23 Dec 2026; awaiting its tester and merge) |
| NFR-22 | Profiles deterministic (two builds of an untouched folder identical; stated orders and ties) and the Python reference's JSON byte-identical, `terms` on BM25's f64 footing | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| NFR-23 | Every existing answer byte-identical to `main`'s on the 10k corpora, the judged set, the usage scenarios and the reference comparison; the 181 untouched; only the state section and `MANIFEST` change among existing index files | CAP-27 | Implemented (S6-T28 Part 2 on `task/S6-T28`; verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63`) |
| NFR-24 | The stored section's bytes and share, and the time it adds to a build, a one-file update and an open, measured on the real code; a build over 15 % slower than `main`'s listed as a shortfall | CAP-27 | Implemented (S6-T28 on `task/S6-T28`: the sizes measured in Part 2; the times measured by the two timing runs of 3 Dec 2026, set B: a full build +3.9 to +9.0 % over `main`'s at `bf54bd3` and +0.4 to +3.6 % at `4bf9cb6`, under the 15 % bar on every 10k corpus, no shortfall; a one-file update +1.0 to +5.7 % and an open +0.6 to +1.6 % at `4bf9cb6`, with no bar) |
| NFR-25 | The time and the peak footprint of an update that changes nothing are not above 0.13.15's on any cell of FR-52's paths; an empty list onto 48,000 files takes at most a quarter of 0.13.15's time; one changed file and 2,000 added files are within 0.13.15's spread | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |
| NFR-26 | The test errs toward writing: for every case it calls "nothing", the forced write differs only in FR-51's fields; a planted fault per term fails a named test | CAP-28 | Implemented (S6-T56 Part 2 on `task/S6-T56`; accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026, recorded for his review; not Validated) |

## Contracts (CON)

| ID | Schema | Purpose |
|---|---|---|
| CON-01 | `contracts/search-tool.schema.json` | Shared search tool contract |
| CON-02 | `contracts/tool-request.schema.json` | Tool request envelope |
| CON-03 | `contracts/snapshot-interchange.schema.json` | Python→Zig interchange |
| CON-04 | `contracts/embedding-provider.schema.json` | Embedding provider protocol |
| CON-05 | `contracts/access-rules.schema.json` | Path→label access rules |

Pending additive, versioned changes (backward compatible, INV-07):

- CON-01 gains an optional `support`/`confidence` field for CAP-14 (FR-14).
- CON-03 gains an optional structural-kind field for CAP-15 (FR-15).
- CON-03 **and** the Zig manifest/`index_status` gain a chunker id/version so the
  durable path can validate chunker identity — required to unblock CFT-09.

CAP-19's tool payload changes (CON-01/CON-02: `contracts/tools/*.schema.json`, contracts 2.0.0) and its manifest v2 / source-section / `HYBLEX02` / INDEX-STATE v2 formats are implemented (S3-T1 to S3-T6). Its CON-03 (interchange) is **not** extended: `import-json` still writes a v1 manifest with no chunker id. CFT-09 stays blocked for that reason (S3-T8 Report): the chunker id travels manifest v2 → `index_status` (`chunkers`), but nothing migrates it through interchange.

## Conflict register (CFT)

Every recorded tension between requirements. A capability may not move past the
process's **conflict-check gate** until each conflict it touches is settled. This
section is the point of the whole register.

**Resolution types depend on what the conflict touches** (enforced by the
[validator](#change-control)):

- Conflict **between non-invariant requirements** → `Resolved` or
  `Accepted with rationale`.
- Conflict **involving an invariant (INV)** → `Resolved` (with evidence of
  compliance), `Blocked` (until evidence exists), or `Invariant-change` (a named
  maintainer explicitly changes the invariant). An INV conflict may **not** be
  `Accepted with rationale` on an unmeasured assertion — invariants are
  non-negotiable.

| ID | Between | Tension | Resolution | Status |
|---|---|---|---|---|
| CFT-01 | CAP-12 (per-user adaptive ranking) ↔ INV-08 / NFR-03 (deterministic ordering) & recreation "reproducible results" | Per-principal, history-dependent ranking makes output depend on who asks and when, which reads as non-deterministic/non-reproducible. | Determinism is scoped to the tuple *(index generation, principal, policy id)*. Given a fixed policy id and principal, ordering stays deterministic for equal scores; the frozen holdout gate always evaluates under a pinned policy id. Adaptation is versioned and replayable, not free-running. | Resolved (design) |
| CFT-02 | CAP-13 (MCP/network adapter) ↔ INV-06 / NFR-01 (dependency-free base) | A network adapter pulls in dependencies and a transport the base mode does not have. | The adapter is an **optional layer**; the base local mode stays dependency-free and runnable without it. Authorization (INV-03) and the text-only/no-caller-vectors boundary still apply through the adapter. | Resolved (design) |
| CFT-03 | CAP-12 (interaction ledger) ↔ INV-09 (complexity earned by measurement) | Building learning infrastructure before a measured relevance bottleneck could be "complexity in anticipation." The claim that capture is cheap/reversible is currently unmeasured. | INV conflict — cannot be accepted on assertion. **Blocked** until Stage-1 capture overhead is measured (its own acceptance gate) and a maintainer confirms it does not violate INV-09; each later adaptation stage remains independently gated by measurement per `docs/learning-loop.md`. | Blocked |
| CFT-04 | CAP-14 (trust-calibration) ↔ INV-01 (retrieval≠generation) | A "confidence" score could drift into a generative judgment of whether the answer is true, blurring the retrieval/generation line. | The signal is defined strictly as a deterministic function of retrieval features (scores, rank agreement, gaps, supporting count) — no model call. It calibrates evidence strength, not answer truth. | Resolved (design) |
| CFT-05 | CAP-14 (support field) ↔ CON-01 / INV-07 (contract backcompat) | Adding a field to the evidence response could break existing consumers. | Optional, versioned field; unaware consumers ignore it. | Resolved (design) |
| CFT-06 | CAP-15 (structure-aware chunking) ↔ FR-09 (incremental reuse), Python path | New chunk boundaries change chunk ids, which could silently invalidate reused chunks/vectors. | Scoped to the **Python** reference path, which records chunker id (FR-02) and whose FR-09 reuse already fails closed on chunker change, forcing a clean re-embed. Identity stays deterministic. | Resolved |
| CFT-07 | CAP-15 (structure-aware chunking) ↔ INV-06 / NFR-01 (dependency-free base) | Syntactic parsing may need a language-parser dependency. | Opt-in per language; base mode stays dependency-free line-window; parse failure falls back deterministically. | Resolved |
| CFT-08 | CAP-13 (MCP adapter) ↔ INV-03 (pre-rank authorization) | An external agent could try to supply its own principal or query vectors to widen access. | Adapter injects the trusted principal from config/host context and rejects caller-supplied principal/vectors — the boundary already proven for the JSON-RPC gateway. | Resolved |
| CFT-09 | CAP-15 (structure-aware chunking) ↔ INV-04 (chunker identity as index data), durable Zig path | The interchange schema (CON-03) and the Zig manifest/status do **not** carry a chunker id/version today, so the durable path cannot validate that a snapshot's chunker matches, and cannot fail closed on a mismatch. | **Blocked** until a versioned chunker-identity field is added through CON-03 → Zig manifest/`index_status`, with a migration/backcompat plan (INV-07). Until then CAP-15 is scoped to the Python path only. *S3-T8 (2026-10-31): manifest v2 (S3-T1) and `index_status` `chunkers` (S3-T4) now carry the id and per-file chunker, but interchange (CON-03) does not, and no migration test covers interchange → manifest → status, so this stays Blocked.* | Blocked |
| CFT-10 | CAP-11 / FR-12 graded relevance gate ↔ INV-09 (complexity earned by measurement) | A new evaluator, WANDS adapter, CI gate, and evidence artifacts could become complexity in anticipation. | Resolved by recorded evidence: an existing hash/fusion regression, the failed 41,377-chunk WANDS representation, the corrected 10k lexical run, and the BGE comparison all exercise the mechanism; CI remains tiny and dependency-free. | Resolved |
| CFT-11 | CAP-11 E-01A ↔ INV-03 / FR-08 | A generic “user folder” may mix authorization domains; catalog paths and reports could flatten or expose them. | Scope v1 to one local data owner and one visibility boundary. Mixed-label/team evaluation remains outside the workflow until an authorization-aware profile is designed; pack/default-report artifacts omit content and absolute roots and stay local without publication authority. | Resolved (scope) |
| CFT-12 | CAP-11 E-01A ↔ INV-11 | A workflow handling tuning and holdout could contaminate the frozen gate or silently change it after review. | Separate suites, cross-split uniqueness validation, explicit human confirmation over exact hashes, fail-closed mutation checks, separate reports, and no automatic tuning/model selection from holdout results. | Resolved (design) |
| CFT-13 | CAP-11 E-01A ↔ INV-09 | A pack schema, validator, and runner add tooling before representative evidence exists. | E-01 is already the recorded blocker; bound v1 to content-free intake/validation and orchestration over the existing evaluator, with removal as the rollback if it fails to produce a confirmed pack. | Resolved (bounded experiment) |
| CFT-14 | CAP-11 E-02 / FR-12 ↔ INV-10 | Positive-only metrics cannot describe negatives; unknown judgments could falsely become unsupported queries. | Explicit v3 labels, positive-only denominators, separate negative diagnostics, null reasons and fixed arithmetic acceptance cases. See [E-02](cap-11-e02-negative-evaluation.md); implementation evidence pending. | Resolved (design) |
| CFT-15 | CAP-11 E-02 ↔ FR-08 / INV-03 | A suite-controlled principal or report identity could leak hidden data. | Trusted context into real prefilter, keyed restricted-context binding, visible corpus identity, redacted v3 default reports and hidden/absent acceptance tests; no implementation/approval claim. | Resolved (design) |
| CFT-16 | CAP-11 E-02 ↔ INV-07 / E-01A | New suite/report/profile formats could silently change legacy runs or expand sealed real-folder packs. | Preserve default v1/v2 semantics; version new formats; keep E-01A unchanged and v3 unsupported until its own final-amendment approval. | Resolved (scope/design) |
| CFT-17 | CAP-16 ↔ FR-03/06 / INV-01/02 | Copying filename terms into body chunks distorts scores and may imply answer support. | Separate file-level field, explicit navigation origin and real chunk anchors; opt-in modes preserve default content behavior. See CAP-16; implementation/approval pending. | Resolved (design) |
| CFT-18 | CAP-16 ↔ INV-03 / FR-08/09 | Filename paths/statistics or stale labels could reveal forbidden sources. | Same trusted prefilter, consistent-label validation, hidden/absent parity and atomic refresh. See CAP-16; implementation/approval pending. | Resolved (design) |
| CFT-19 | CAP-16 ↔ INV-04/07 | Added filename persistence/contracts could silently change old snapshots. | Versioned channel/manifest/import capability, full separate-directory rebuild, legacy content parity and explicit unavailable errors. Exact format freeze precedes build. | Resolved (design) |

| CFT-20 | CAP-19 ↔ INV-03 / FR-08 | Root scope and per-root statistics do not isolate labels inside a root. | Extend trusted prefilter to all surfaces; require visible-scope statistics/vocabulary/counts and hidden/absent tests; disclose timing limits. See CAP-19 review. | Resolved (design) |
| CFT-21 | CAP-19 ↔ INV-02/07 / FR-02 | Normalized chunk text cannot supply byte-exact source reads. | Retain versioned checksummed source bytes and line mappings atomically; legacy missing-source indexes return explicit capacity errors. | Resolved (design) |
| CFT-22 | CAP-19 ↔ CAP-13 / FR-13 | Nine tools and byte parity contradict four read tools and semantic parity. | Preserve CAP-13 baseline; CAP-19 opt-in extension uses semantic payload parity, trusted context and separately authorized writes. | Resolved (design) |
| CFT-23 | CAP-19 ↔ INV-01 / CAP-14 | Empty retrieval was presented as proof that no answer exists. | Scope empty to returned hits/page; report corpus completeness; use retrieval-limited language without answerability guarantees. | Resolved (design) |
| CFT-24 | CAP-21 ↔ INV-09 | A vector section, two operations and an identity check before judged evidence that host vectors help on this engine. | Blocked until a J2 semantic slice, measured through the import path, shows hybrid beating lexical on its held-out half with no control loss. See CAP-21 §8. | Blocked |
| CFT-25 | CAP-21 ↔ CAP-13 / FR-13 | MCP takes no vector, so its default search is refused on an index with vectors. | MCP stays text-only; a vector-less hybrid request answers lexically with a warning (FR-30). | Resolved (design) |
| CFT-26 | CAP-21 ↔ INV-04 | The engine checks only dimensions, so host vectors could meet query vectors of another model. | One identity per generation, named and checked on every query vector and attach; model change by migration (FR-29). | Resolved (design) |
| CFT-27 | CAP-21 ↔ NFR-13 | 384-d `f32` vectors at 10k files compute to the 64 MiB cap once loaded. | Vector section loaded only by vector queries; the vector query's bound and `int8` decided on measurement. | Resolved (scope) |
| CFT-28 | CAP-21 ↔ NFR-12 / FR-20 | Two-phase writes two generations per embedding round, each larger. | `apply` without vectors unchanged; attach write cost measured; batching, D2-5 and delta sections bound it. | Resolved (scope) |
| CFT-29 | CAP-23 ↔ FR-11 / FR-20 | A reader that has read `MANIFEST` but not opened the sections can find them deleted through the command line, where today nothing is. | Two kept: only a reader two publishes behind fails (`FileNotFound`, retry succeeds); open readers unaffected on macOS/Linux/Android; `--keep-generations all` keeps today's behaviour. See CAP-23 §8. | Resolved (scope) |
| CFT-30 | CAP-23 ↔ FR-24 / FR-20 | `searchd apply` would prune by default while `ss_apply_changes`, documented as publishing exactly as `searchd apply` does, would not. | Ruling 4 keeps the C ABI and Dart defaults; the host app passes 2; the header comment names the difference. See CAP-23 §8. | Accepted with rationale |
| CFT-31 | CAP-24 ↔ FR-01 / CAP-09 | The Zig walk mirrors the Python reference's candidate set, and the chunk goldens come from the Python walk. | The Python reference takes the same rule; every fixture folder is read in full today, so the goldens do not move. See CAP-24 §8. | Resolved |
| CFT-32 | CAP-24 ↔ INV-07 / NFR-02 | A new meta key in every walk-built manifest. | Additive; older readers ignore unknown meta keys (tested); no format version, header or flag change; an older engine updating a newer index drops the newly read files again, recorded. See CAP-24 §8. | Resolved (design) |
| CFT-33 | CAP-24 ↔ FR-12 / CAP-11 | Reading more files moves the ranking of judged questions whose answers were readable before (typed file@1 over readable-now 94 → 90 on the prototype). | Causes are ranking and the ten-result cut, owned by plan steps H5 and H6; each worsened question listed with its cause; ranking not tuned here. See CAP-24 §8. | Accepted with rationale |
| CFT-34 | CAP-25 ↔ FR-25 / CAP-19 | An index keeps source bytes only for retained roots, so a scan of a non-retained root finds nothing. | Counted as `not_scanned.not_retained`, the answer is `truncated`, and the user document says so. See CAP-25 §8. | Resolved |
| CFT-35 | CAP-25 ↔ CAP-13 / NFR-09 | The MCP server answers one request at a time and has no cancel; a scan holds it for up to its budget. | Bounded by the budget (2 s default, 30 s at most); cancel is a later capability. See CAP-25 §8. | Accepted |
| CFT-36 | CAP-25 ↔ `grep`'s conventions | `\w` without `_`, Unicode `\d`, and every `str.splitlines` terminator differ from `grep`. | Ruling O-1: stated in the user document with an example; the agreement test records its exclusions. See CAP-25 §8. | Resolved |
| CFT-37 | CAP-27 ↔ authorization / FR-19 | `terms` scored against the whole index's counts carry hidden files' words into a visible file's payload through df. | Ruling P4: N and df over the visible scope, as search; the hidden-versus-absent test on every interface with a scope. See CAP-27 §8. | Resolved |
| CFT-38 | CAP-27 ↔ FR-25 / CAP-19 | A stored record for a file whose bytes are not kept could hold text the index does not. | Ruling P11: text fields hold only lines the index keeps as chunk text; `content_hash` `null` for such a file. See CAP-27 §8. | Resolved |
| CFT-39 | CAP-27 ↔ NFR-03 / INV-08 | The walk's recorded time changes the state section and `MANIFEST` of a walk-built index. | Ruling P12: the files' times, not the clock's; never a change detector; changed digests listed. See CAP-27 §8. | Resolved |
| CFT-40 | CAP-27 ↔ CAP-23 / NFR-17 | `main`'s `searchd` does not prune `profile-N.hybprf`, so superseded profile files can stay after it updates an index. | Bounded, never bound by a manifest; a newer engine's prune removes them. See CAP-27 §8. | Accepted |
| CFT-41 | CAP-27 ↔ CAP-13 / NFR-09 | On an index without the section, `folder_profile` profiles every file in scope, holding the one-request MCP server. | The old-index path is ruling P2's one-time cost; every new index has the section. See CAP-27 §8. | Accepted |
| CFT-42 | CAP-28 ↔ FR-49 | "written by every build and update" against an update that writes no profile section. | FR-57: "every update that publishes". See CAP-28 §8. | Resolved |
| CFT-43 | CAP-28 ↔ generation lifecycle | The lifecycle document says every folder writer publishes. | The document says a writer publishes unless it changes nothing. See CAP-28 §8. | Resolved |
| CFT-44 | CAP-28 ↔ S4-T6 reload | A server reloaded, and paid the first query's key pass again, for a generation that did not move. | FR-55: reload only after a published update; a test in each server (ruling 17). See CAP-28 §8. | Resolved |
| CFT-45 | CAP-28 ↔ CAP-23 / FR-32 / FR-33 | A kept update has no publish, so `keep_generations` prunes nothing. | Ruling 15: a kept update prunes nothing and says no prune count; the next publishing update prunes; D10 stays the maintainer's and open. See CAP-28 §8. | Resolved |
| CFT-46 | CAP-28 ↔ the compatibility tests | "The first update of an older index publishes the current format" was a no-change update. | An older form is a change (FR-51). See CAP-28 §8. | Resolved |
| CFT-47 | CAP-28 ↔ tests that made a generation by a no-change update | They expected generation N+1. | Reworked to change a file first (ruling 19). See CAP-28 §8. | Resolved |

New conflicts append as `CFT-48`, … Record the conflict even if you resolve it
immediately — the record is the value.

## Traceability

The intended chain for any capability:

```text
UC-NNN (why)  ->  CAP-NN (what)  ->  FR/NFR (requirements)  ->  CON (contracts)
                                          |
                                   INV (must comply)
                                          |
                              tests + EXPERIMENTS.md (evidence)
```

If any link is missing for a capability, it is not ready to build.

## Change control

This register changes **only through** [the capability process](../capability-process.md).
Every change:

1. assigns stable IDs and updates the relevant tables;
2. records any new conflict in the conflict register;
3. is landed with the same evidence discipline as code (tests / `EXPERIMENTS.md`);
4. is reflected in [`PROJECT-STATE.md`](../../PROJECT-STATE.md) when it changes current behavior.

**Automated guard.** [`scripts/check_requirements.py`](../../scripts/check_requirements.py)
validates the register against **every declared source of truth** on each push/PR
(see `.github/workflows/checks.yml`): unique IDs; allowed status tokens; valid
CAP/UC/CON references; existing capability-spec, use-case, and schema files;
one-to-one FR/NFR coverage between the register and `specification.md`;
**catalog ↔ FR-index ↔ capability-spec requirement agreement** (a capability's
catalog Key requirements, the FR-index reverse mapping, and the spec's declared
FRs must match); each capability spec carrying a Dependencies section and a
maintainer-approval block; and the rule that an INV conflict is never merely
"Accepted". Each failure mode has a negative unit fixture in
`tests/test_requirements_validator.py`. Drift fails CI.
