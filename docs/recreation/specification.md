# Search Simpli executable specification

Status: reconstruction contract for the implemented reference and durable-engine path.

> This document is authoritative for the **detailed behavior** of functional
> requirements (FR) and non-functional requirements (NFR). For the consolidated
> view of every requirement — capabilities, use cases, invariants, and the
> conflict register — see the [requirements register](../requirements/README.md).
> New requirements enter via the [capability process](../capability-process.md).

## 1. Scope

### In scope

- selected UTF-8 text and source files under a configured root;
- deterministic line-based chunks with stable ids and citations;
- BM25 lexical retrieval;
- optional semantic retrieval through a versioned provider;
- independent lexical/vector candidates fused by reciprocal-rank fusion;
- path and required-label authorization before ranking;
- LLM/agent-facing read-only tools;
- judged-query evaluation and reproducible performance benchmarks;
- Python reference indexes and immutable Zig snapshots;
- content-hash reuse for unchanged files and vectors.

### Out of scope for the base recreation

- direct LLM generation calls;
- arbitrary filesystem access from the model tool;
- PDF/Office/OCR parsers inside the core engine;
- authenticated identity issuance;
- HNSW, WAND, quantization, sharding, and replication without benchmark evidence;
- claims of production relevance from authored diagnostic fixtures.

## 2. Functional requirements

### FR-01 — Source discovery

The indexer recursively discovers configured text/source extensions, skips ignored or hidden build directories, reads UTF-8 safely, records skipped files, and stores a root-relative POSIX path plus SHA-256 for every admitted source. Since contract 2.9.0 (S6-T23, FR-34) the Zig walk and the Python reference admit every regular file whose bytes are text under `text-sniff-v1`, with any extension or none, and count the files they do not read by kind (FR-35).

### FR-02 — Chunking and identity

Chunks retain source path, one-based start/end lines, content, token counts, and required labels. Chunk identity deterministically incorporates source location/span and content. The index records the chunker id and parameters.

### FR-03 — Lexical retrieval

The reference implements case-insensitive tokenization and corpus-level BM25. The Zig engine persists document lengths, dictionary entries, document frequency, and postings so reopening does not require tokenizing stored text.

### FR-04 — Semantic retrieval

Supported progression:

- `none`: safe dependency-free default;
- `hash`: deterministic mechanical test channel, never described as semantic;
- `cooccurrence`: dependency-free corpus-trained PPMI baseline;
- `neural`: provider-neutral, batched document/query embeddings with an exact model/runtime conformance id.

Every vector index records model id, dimensions, normalization, and semantic status. Query vectors must match the stored identity and dimensions.

### FR-05 — Hybrid ranking

Lexical and vector ranks are calculated independently. Candidate ranks beyond `candidate_k` are removed, RRF combines the remaining ranks, and results are ordered deterministically with document identity as the final tie-breaker. `candidate_k` must be at least `top_k`.

### FR-06 — Evidence response

Every result includes chunk id, path, start/end lines, stored content, fused score, and available component ranks/scores. A context envelope instructs an answer model to cite evidence and acknowledge insufficient support.

### FR-07 — Tool surface

Expose these read-only operations through newline-delimited JSON-RPC or an equivalent adapter:

1. `search_knowledge`
2. `read_chunk`
3. `list_sources`
4. `index_status`

Unknown methods/parameters and invalid bounds return structured errors. A malformed input line must not terminate the process.

### FR-08 — Authorization

Path rules assign canonical all-required labels. The caller principal is trusted configuration or authenticated context, never an LLM-controlled search parameter. Unauthorized documents receive neither lexical nor semantic ranks and are absent from search, listing, and read operations. Denied and unknown chunk reads are indistinguishable.

### FR-09 — Incremental preparation

A compatible prior index may reuse unchanged chunks and stored vectors. Compatibility fails closed on root, chunker, vector mode, embedding identity, or absent source hashes. Changed/new chunks are embedded in batches; deleted files disappear. Transiently unreadable previously indexed files are explicitly reported as stale if retained.

### FR-10 — Python/Zig interchange

A versioned neutral JSON contract carries generation, analyzer id, embedding id/dimensions, chunks, citations, vectors, and required labels. Zig validates bounds and consistency before publishing a snapshot.

### FR-11 — Durable snapshot

The Zig path stores versioned checksummed document/vector and lexical sections. A manifest binds their generation, names, sizes, counts, checksums, analyzer, and embedding identity. Publication writes generation-unique files, syncs them, and atomically replaces the manifest. A writer lock serializes publication.

### FR-12 — Evaluation and benchmarks

Judged queries compare lexical, vector, and hybrid modes. Binary suites remain
backward compatible; graded suites record relevance 1–3 and report nDCG@k in
addition to success@k, macro recall@k, and MRR@k. A result can satisfy one
path/chunk judgment at most once. A reproducible profile binds corpus hashes,
suite, selection/rendering rules, retrieval modes, vector/model identity, and
cutoff. Smoke gates support explicit metric floors and same-profile baseline
regression tolerances; a baseline from a different profile fails closed. Raw
results are machine-readable and documentation states dataset/license,
hardware/runtime, sampling, grade mapping, synthetic assumptions, failures, and
what is not proven.

**Proposed E-01A amendment (not built):** add a versioned real-folder judgment
pack that inventories source/chunk identity without copying content, separates
tuning from holdout, requires an explicit human confirmation over corpus and
suite hashes, rejects drift or split leakage, and evaluates both splits over one
compatible index. See the pending
[CAP-11 E-01A record](../requirements/cap-11-e01a-judgment-packs.md).

## 3. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Base Python indexing/search runs on Python 3.11+ without third-party dependencies. |
| NFR-02 | Persistent formats are versioned, bounded, checksummed, and backward compatibility is explicit. |
| NFR-03 | Query result ordering is deterministic for equal scores. |
| NFR-04 | The Zig query core uses caller-owned bounded workspaces rather than per-query unbounded allocation. |
| NFR-05 | Forbidden content is filtered before ranks, not removed only from final output. |
| NFR-06 | Optional neural imports are lazy and fail with concise provider errors. |
| NFR-07 | Every material design change is backed by tests or a recorded experiment. |
| NFR-08 | Documentation distinguishes implementation, observation, hypothesis, and future option. |

## 4. Logical contracts

### Document

`id`, source path/URI, content hash, metadata, required authorization labels.

### Chunk

Stable id, document/source identity, content, line or byte span, tokens/length, chunker identity, required labels.

### Embedding

Chunk id, exact model id, dimensions, normalization, vector.

### Search request

Query text, retrieval mode, `top_k`, `candidate_k`, optional path prefix, trusted principal context, and internal query vector only below the gateway boundary.

### Search result

Chunk id, citation, content, fused score, component scores/ranks, and index/model metadata.

The JSON schemas under `contracts/` are authoritative for cross-process payloads.

## 5. Required commands

An equivalent recreation should support these workflows, even if wrappers are renamed:

```sh
python3 search.py index <folder> --out <index.json>
python3 search.py query <index.json> "<question>"
python3 search.py context <index.json> "<question>"
python3 knowledge_tools.py <index.json>
python3 evaluate.py <index.json> <judgments.json> --top-k 3
python3 export_zig.py <index.json> --generation 1 --out <snapshot.json>
python3 zig_gateway.py <index.json> <zig-snapshot-dir>
```

```sh
cd zig
zig build test
# <snapshot-dir> fresh, or holding only generations below the payload's:
# a number at or below its highest is refused (StaleGeneration)
zig build run -- import-json <snapshot-dir> <snapshot.json>
zig build run -- serve <snapshot-dir>
zig build -Doptimize=ReleaseFast
./zig-out/bin/searchd benchmark 8000 32 51 hybrid
```

## 6. Phase acceptance gates

| Phase | Required evidence |
|---|---|
| A — local lexical slice | Folder index, exact query, cited context envelope, tests for chunking/search/path scope |
| B — semantic/evaluation | Controlled lexical miss recovered semantically; hash regression labeled; judged metrics saved |
| C — Zig retrieval core | BM25/cosine/RRF tests, deterministic ties, Python/Zig golden ordering |
| D — persistence | Corruption rejection, section round trip, atomic publish/open/query, real test-runner count |
| E — agent boundary | Search/read/list/status schemas, structured errors, text-only embedding gateway handshake |
| F — authorization/update | Pre-rank isolation in both channels, denied-read behavior, change/add/delete/reuse tests |
| G — measurement | Raw indexing/query benchmarks, stage isolation, before/failed/after record for optimizations |

## 7. Documentation obligations

After each phase:

1. append an experiment entry with hypothesis, setup, observation, what worked, what failed, limits, and conclusion;
2. update the continuation state with exact current behavior, test evidence, commands, unresolved choices, and best next step;
3. update architecture/theory only when evidence changes a durable conclusion;
4. store raw judgments and benchmark results in machine-readable files;
5. never replace a failed attempt with a success-only narrative.

## Proposed requirements (pending promotion)

These requirements have been drafted through the
[capability process](../capability-process.md); most are **not yet built**
(CAP-13, CAP-16 and CAP-19's rows are built and marked `Diagnostic · implemented`). Their
canonical text lives in their capability spec until step 8 promotes it into §2/§3
above. They are listed here so the authoritative specification acknowledges every
requirement the [register](../requirements/README.md) tracks — no requirement
exists only in the register.

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-13 | MCP adapter binds the FR-07 operations with injected trusted principal, no caller vectors, and semantic (not byte) parity with the direct surface. | [CAP-13](../requirements/cap-13-mcp-adapter.md) | Diagnostic · implemented |
| FR-14 | First-class, retrieval-derived (non-generative) support/confidence signal in the evidence response; low-support flagging; changes FR-06. | [CAP-14](../requirements/cap-14-trust-calibration.md) | Proposed |
| FR-15 | Structure-aware chunking on syntactic units for supported languages with deterministic line-window fallback; changes FR-02. | [CAP-15](../requirements/cap-15-structure-aware-chunking.md) | Proposed |
| FR-16 | Opt-in filename/combined lexical search with real passage anchors, explicit origin, pre-rank isolation, deterministic ranking and versioned channel refresh/migration; default content behavior unchanged. | [CAP-16](../requirements/cap-16-directory-filename-search.md) | Diagnostic · implemented (S4-T2) |
| NFR-09 | Optional interface adapters (MCP/HTTP) are isolated so the base local mode stays dependency-free. | [CAP-13](../requirements/cap-13-mcp-adapter.md) | Diagnostic · implemented |

Proposed extensions to existing requirements (implemented behavior above remains
unchanged): [CAP-11 / E-02](../requirements/cap-11-e02-negative-evaluation.md)
extends FR-12 with explicit suite-v3 answerability labels, separate negative
diagnostics, optional diagnostic policy metrics, trusted visibility contexts and
versioned profiles. SQ-01 specifies the design; SQ-02 requires its own named
maintainer approval. It does not implement FR-14, change the public evidence
contract, or expand the separately proposed E-01A pack workflow.


### CAP-19 — folder knowledge extension (S3, built and verified on fixtures)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-17 | Positional phrase/prefix/words finding with original-text offsets | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-18 | Markdown structure and recorded chunker identity | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-19 | Multiple roots with trusted visible-scope authorization/statistics | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-20 | Bounded host-fed changes and atomic generation publication | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-21 | Deterministic rename detection without content deduplication | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-22 | Find, outline, byte-exact source spans and paged files | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-23 | Versioned shared tool schemas and model skill instructions | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-24 | Opt-in MCP extension with semantic parity and authorized writes | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| FR-25 | Scoped retrieval metadata; empty is not proof of absence | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| NFR-10 | Phrase/words latency and generation-bound paging | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| NFR-11 | Positional segment size budget | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| NFR-12 | Full/incremental indexing time and memory budgets (one-changed-file bound in the shipped build: ReleaseFast since S6-T29, ReleaseSmall from S4-T1 until then) | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| NFR-13 | Bounded caller-owned workspaces and bounded reads | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |
| NFR-14 | Dependency-free MCP server and conformance client | [CAP-19](../requirements/cap-19-folder-knowledge.md) | Diagnostic · implemented |

Status `Diagnostic · implemented` means built and verified on the invented family-folder fixture and the generated 10k corpus (S3-T1 to S3-T7, evidence in the task files), not on a user-derived corpus. NFR-13 is Diagnostic · implemented since S4-T1 (its 64 MiB arena-cap test, `zig/src/tests/nfr13_arena_test.zig`). Detailed behavior remains in CAP-19. Existing behavior is unchanged.

### CAP-20 — direct folder search (S6-T2)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-26 | `searchd search <folder> "<query>"`: the same answers as `index --filename-index` then `query`/`evidence`, with no index directory, writing nothing | [CAP-20](../requirements/cap-20-direct-folder-search.md) | Implemented and verified (S6-T2) |
| NFR-15 | Direct search creates no file or directory anywhere; its cost against the index path is measured, not assumed | [CAP-20](../requirements/cap-20-direct-folder-search.md) | Implemented and verified (S6-T2) |

### CAP-21 — host-supplied vectors (S6-T6, proposed, not approved)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-27 | A writer-capable host attaches vectors by chunk id under one identity, publishing one generation; `apply` carries vectors and writes the identity | [CAP-21](../requirements/cap-21-host-supplied-vectors.md) | Proposed |
| FR-28 | `list_unembedded`: chunks without a vector, paged, generation-bound, within the caller's scope | [CAP-21](../requirements/cap-21-host-supplied-vectors.md) | Proposed |
| FR-29 | One embedding identity per generation, named and checked on every query vector and attach; model change is a migration | [CAP-21](../requirements/cap-21-host-supplied-vectors.md) | Proposed |
| FR-30 | Hybrid with no query vector answers lexically with a warning; vector coverage reported over the visible scope | [CAP-21](../requirements/cap-21-host-supplied-vectors.md) | Proposed |
| NFR-16 | Vectors in their own versioned section, loaded only by vector queries; lexical answers and memory unchanged; vector costs measured before promotion | [CAP-21](../requirements/cap-21-host-supplied-vectors.md) | Proposed |

### CAP-22 — query warnings under every search field (S6-T5)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-31 | `ss_query` computes `warnings` under `search_field` `both` (`content`'s, except that a word a visible file name holds is not unmatched) and `filename` (`query_term_unmatched` only, for a word no visible file name holds); a word only hidden files hold is reported as an absent word | [CAP-22](../requirements/cap-22-field-warnings.md) | Implemented (S6-T5) |

### CAP-23 — the command line keeps two generations by default (S6-T11, proposed, not approved)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-32 | `searchd index` (full and `--update`) and `searchd apply` keep two generations unless `--keep-generations N` or `--keep-generations all` says otherwise; `ss_index_folder`, `ss_apply_changes`, `ss_import_json` and Dart keep their default (nothing deleted) | [CAP-23](../requirements/cap-23-cli-generation-retention.md) | Proposed |
| FR-33 | A command-line publish says what retention removed: the prune fields whenever retention is in effect, one stderr line when files were deleted | [CAP-23](../requirements/cap-23-cli-generation-retention.md) | Proposed |
| NFR-17 | With the command line's defaults at most two complete generations after a publish; deletion confined to the engine's own superseded section files directly inside the index directory | [CAP-23](../requirements/cap-23-cli-generation-retention.md) | Proposed |

### CAP-24 — which files are text (S6-T23, accepted under the maintainer's direction of 22 Nov 2026)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-34 | The walk (`searchd index`, `--update`, `searchd search`, `ss_index_folder`) reads a regular file when its bytes are text under `text-sniff-v1`: an invalid record path is not read (`bad_name`) and never fails the walk; dot-files and ignored directories are not walked; a skip-listed extension is not opened; a name with one of the 19 extensions read before 2.9.0 is not sniffed and is read as before (valid UTF-8 decides; amended by S6-T23 rework 1); else the first 8,192 bytes decide (empty text; UTF-16/32 mark `unreadable`; NUL or more than 1 % control bytes `binary`; not UTF-8 `unreadable`); a text file is read whole as before. Changes FR-01; the Python reference walks the same | [CAP-24](../requirements/cap-24-which-files-are-text.md) | Implemented (S6-T23 Part 2, awaiting merge) |
| FR-35 | A walk's report counts not-read files by kind, without paths: `not_read` on the `--update` and `ss_index_folder` JSON, ` not_read=N` on the `index` line and in the `search` stderr line; Dart `IndexFolderReport.notRead`; not in the manifest's `skipped` | [CAP-24](../requirements/cap-24-which-files-are-text.md) | Implemented (S6-T23 Part 2, awaiting merge) |
| FR-36 | A walk-built generation records `"readable":{"id":"text-sniff-v1","head_bytes":8192,"control_share_max":0.01}` in the manifest meta; host batches and imports write none; older readers ignore it; an index built before 2.9.0 takes the newly readable files at its next update without a rebuild | [CAP-24](../requirements/cap-24-which-files-are-text.md) | Implemented (S6-T23 Part 2, awaiting merge) |
| NFR-18 | No extra open for a known-text name, one read of at most 8,192 bytes for any other name; on the three 10k corpora answers byte-identical and index folders differing only in `MANIFEST` | [CAP-24](../requirements/cap-24-which-files-are-text.md) | Implemented (S6-T23 Part 2, awaiting merge) |

### CAP-25 — pattern search, `scan` (S6-T24, accepted under the maintainer's direction of 22 and 23 Nov 2026)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-37 | A read-only operation `scan` on every interface (`searchd scan <dir>`, `searchd scan --folder <folder>`, `ss_scan`, RPC and MCP `scan`, Dart `scan`, the Python reference); a hit is a line with root, path, line, text (512 bytes at most), code-point offsets and context; order root, path, line | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |
| FR-38 | Literal by default; a regex subset per line, refused outside it with `pattern not supported at byte <n>: <reason>`; `case` sensitive, insensitive (simple fold) or smart; `whole_word`; `\w` the analyser's word code points without `_`, `\d` Unicode Nd; the reference accepts, refuses and matches the same | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |
| FR-39 | Over an index, the source section's bytes, with unscannable files counted and `truncated`; over a folder, the walk's text rule and the shared read-and-caps function, nothing written, `root_id` `r-legacy`, hits identical to an index of the folder | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |
| FR-40 | Paging by `next_cursor`; a cursor from another generation is a stale cursor, from another request refused; a folder cursor sees adds and removes, not edits; counts attributed to the page where a file finishes | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |
| FR-41 | `time_budget_ms` 1–30,000, default 2,000: `stopped: "time"` with a cursor strictly ahead; a line alone outlasting the budget refused with `capacity`; `stopped` is `none` or `time` | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |
| FR-42 | Every interface that runs a query gives `ss_query`'s `warnings` for the same request (same codes, fields, wording, order; `[]` when none): last in `search_knowledge`'s result on RPC, HTTP and MCP and in the command line's `--json` outputs; without `--json`, one `warning:` line each on stderr and stdout unchanged; the Python reference gives the term warnings | [CAP-22](../requirements/cap-22-field-warnings.md) | Proposed |
| NFR-19 | Matching linear in the line (Pike VM; program ≤ 8,192 instructions; repeats ≤ 255); no allocation per line; one file in memory at a time | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |
| NFR-20 | Ranked, `find` and evidence answers byte-identical on the three 10k corpora and the judged set; the 181 judged questions untouched | [CAP-25](../requirements/cap-25-pattern-search.md) | Proposed |

### CAP-26 — more than one passage per file, and exact copies collapse (S6-T27, filed under the maintainer's direction of 22 Nov 2026)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-43 | `per_file` (1–5, default 1) on every interface: under `both` a file gives up to that many chunks after its first result, each at least half its best chunk's body score (ties in reading order), with `same_file_rank`; no effect under `content` and `filename`; outside 1–5 refused | [CAP-26](../requirements/cap-26-passages.md) | Proposed |
| FR-44 | `collapse` (`none` default, `exact`) on every interface: passages that matched the query's text and are equal under the whitespace rule collapse into the best-ranked, with `also_in` (copies in scope, at most 20, ordered) and `also_in_more`; no effect under `filename`; a result found by its name or title alone takes no part (with a query vector a result the vector channel ranked takes part, and its copies need not match either channel); scope tested before any text is read; fetch past `candidate_k` with one channel, within it with a query vector; `near` refused | [CAP-26](../requirements/cap-26-passages.md) | Proposed |
| FR-45 | With both fields set, collapse first, then per file | [CAP-26](../requirements/cap-26-passages.md) | Proposed |
| NFR-21 | With neither field, or both at their defaults, every answer on every interface byte-identical to the one before; a set field's cost measured and stated | [CAP-26](../requirements/cap-26-passages.md) | Proposed |

### CAP-27 — a profile per file, `profile` and `folder_profile` (S6-T28, accepted by the orchestrator's rulings P1 to P14 of 30 Nov 2026)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-46 | The record `profile-v1`, keys `root_id`, `path`, `kind`, `bytes`, `lines`, `scripts`, `title`, `headings`, `terms`, `dates`, `numbers`, `table`, `modified_ms`, `content_hash`, `same_as`; kind by the decision list K1–K15 over the first 65,536 bytes; `headings` at most 12; `dates` with `months` (at most the latest 24) and `months_more`; `title` `null` for structured, table, log and source without a heading; `terms` tf over the file's chunks, N and df the visible scope's; `content_hash` from the source section | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| FR-47 | A read-only operation `profile` on every interface (`searchd profile <dir> <root_id> <path>`, `ss_profile`, RPC and MCP `profile`, Dart `profile`, the Python reference): `{request, generation, scope, warnings, profile}`; `not_found` as `read_span`; `profile: null` with the warning `not_profiled` for an indexed file without a record | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| FR-48 | A read-only operation `folder_profile` on every interface over roots ∩ labels ∩ `path_prefix`: `files`, `not_profiled`, `kinds`, `scripts` (by first script), `folders` (by root and first path component), `dates` (`files`, `earliest`, `latest`), the 20 `terms` (tf summed over the scope's chunks), `copies` (`files`, `groups`) | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| FR-49 | Every build and update through `apply` writes `profile-N.hybprf` (`HYBPRF01`, XXH3-64) with the file-only fields of every indexed file, bound by a `profile` key in the manifest meta; unchanged files carried; an index without it gives records computed from the source section; a non-retained file's text fields hold only its chunk text | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| FR-50 | A walk-built change records each file's `mtime_ms` from the stat apply already makes, in the state section and the stored record; never used to detect a change; a host's `apply` without it records `null`; `list_files` still writes `null` | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| NFR-22 | Two builds of an untouched folder give byte-identical profile sections; every list ordered and tie-broken by bytes; no clock, locale or seed but `modified_ms`; the Python reference's JSON byte-identical, `terms` on BM25's f64 footing | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| NFR-23 | Every existing answer byte-identical to `main`'s on the three 10k corpora, the judged set, the usage scenarios and the reference comparison; the 181 judged questions untouched; among existing index files only the state section and `MANIFEST` change | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |
| NFR-24 | The section's bytes and share of the index, and the time added to a full build, a one-file update and an open, measured on the real code per corpus; over 15 % added to a 10k build listed as a shortfall with where the time goes | [CAP-27](../requirements/cap-27-a-profile-per-file.md) | Proposed |

### CAP-28 — an update that changes nothing writes nothing (S6-T56, accepted by the orchestrator's rulings 11 to 26 under the maintainer's decision of 18 Dec 2026)

| ID | Short text | Capability spec | Status |
|---|---|---|---|
| FR-51 | The definition: an update changes nothing when the generation it would publish differs from the current one only in its number, the names carrying it and the checksums that follow (the state section's header checksum, the manifest's binding of the state section, the manifest's own checksum, the one-line `INDEX-STATE.json`); anything else (a changed modification time with equal bytes, a rename, a label, a differing option, an older form) is a change | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-52 | An update that changes nothing publishes nothing: no file of the index folder is created, renamed, removed or touched (the lease and the sweep as today), on every update path (`ss_apply_changes`, `ss_index_folder` update, `searchd index --update`, `searchd apply`, `serve` and `mcp` with `--allow-write`, Dart); a kept update prunes nothing | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-53 | One test, in `applyParsed`, after the changes are applied and before anything is merged or numbered; where it cannot tell, it writes | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-54 | The report of an update that kept its generation ends with `"published": false` and is absent from every other report; `generation` is the one current after the call; contracts 2.12.0; Dart `ApplyChangesReport.published` and `IndexFolderReport.published`, `true` when absent; no ABI symbol | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-55 | `serve` and `mcp` reload the index after an `apply_changes` only when it published | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-56 | Every update that changes something publishes the bytes 0.13.15 publishes, section for section; the Python reference keeps its generation the same way | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-57 | FR-49's "written by every build and update" reads "written by every build and every update that publishes" | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| FR-58 | A generation is kept only if the files the write before 0.13.16 checked or replaced pass those checks; a damaged or absent one is a change or the error it was | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| NFR-25 | The time and the peak footprint of an update that changes nothing are not above 0.13.15's on any cell of FR-52's paths; an empty list onto 48,000 files takes at most a quarter of 0.13.15's time; one changed file and 2,000 added files are within 0.13.15's spread | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
| NFR-26 | The test errs toward writing: for every case it calls "nothing", the forced write differs only in FR-51's fields; a planted fault per term fails a named test | [CAP-28](../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | Proposed |
