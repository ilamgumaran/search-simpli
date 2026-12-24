# Local knowledge tool protocol

Status: implemented over standard input/output by both the Python reference (`src/search_platform/tool_server.py`) and persisted Zig engine (`zig/src/interfaces/rpc.zig`, launched with `searchd serve`), and over MCP by `searchd mcp` (S3-T6, [MCP server](mcp-server.md)). Contract 2.0.0 (S3-T4) adds the folder-knowledge methods `find`, `outline`, `read_span`, `list_files`, `roots` and the write method `apply_changes` to the Zig server only, and contract 2.10.0 (S6-T24) adds `scan` and 2.11.0 (S6-T28) `profile` and `folder_profile`; the Python reference keeps the four methods below. The request shapes of the methods to 2.0.0 are in `contracts/tool-request.schema.json` (version 2); every method's request and result schema is in `contracts/tools/`.

## Purpose

The process turns one immutable local index into a narrow read-only capability that an LLM wrapper, skill, or agent can call. It does not give the model arbitrary filesystem access.

Transport is newline-delimited JSON-RPC 2.0: one request object per input line and one response object per output line. Standard input/output keeps the first integration local and dependency-free.

## Start

The product's server is the Zig one, `searchd serve` (JSON-RPC over standard input/output, or loopback HTTP with `--http`), and `searchd mcp` for MCP clients. Build it and serve an index ([README, five-minute start](../README.md#five-minute-start)):

```sh
cd zig && zig build -Doptimize=ReleaseFast && cd ..
./zig/zig-out/bin/searchd index fixtures/knowledge --out .search/demo
./zig/zig-out/bin/searchd serve .search/demo
```

The Python process is the reference implementation of the first four methods, kept to check the Zig server against (it needs no Zig):

```sh
python3 search.py index fixtures/knowledge --out .search/index.json
python3 knowledge_tools.py .search/index.json
```

## Methods

### `search_knowledge`

Parameters: non-empty `query` (valid UTF-8, so the result's `query` is always a string; the Zig service answers invalid text with a JSON-RPC error, `-32700` or `-32602`, and `ss_query` with `NULL` and "query_text is not valid UTF-8", S2-T11), optional `top_k` from 1–100, optional `candidate_k`, optional `path_prefix`, and optional `retrieval_mode` (`lexical`, `vector`, or `hybrid`). Zig vector/hybrid requests also supply `query_vector` matching the snapshot model/dimensions; Python’s current local providers embed internally. The response reports retrieval and index/model metadata.

```json
{"jsonrpc":"2.0","id":1,"method":"search_knowledge","params":{"query":"how are ranks fused?","top_k":5,"path_prefix":"guides/"}}
```

Returns the shared evidence envelope: stable chunk ids, paths, line spans, passages, component ranks/scores, and an answer policy requiring citations and an explicit response when evidence is insufficient.

**S3-T6 (Zig, additive; the v1 fields are unchanged and first):** each item adds, after `ranking`, `root_id` (the root of the chunk's file; the citation `path` is `root_id/path` for a host root) and `section_path` (the heading path of its section, `[]` for a file without headings), and the result adds, after `answer_policy`, `truncated` (a file in scope was given to the engine but not indexed in full: too large, unreadable or over a run's byte budget) and `pending_files` (files in scope still waiting for their bytes), over the same scope as the results, as `find` reports them. An empty `results` list with `pending_files > 0` or `truncated: true` may be an incomplete corpus, not an absence. The C ABI's `ss_query` keeps its contract-2.0.0 output (no folder fields; `contracts/search-tool.schema.json` and the `ss_query` golden unchanged); `contracts/tools/search_knowledge.result.schema.json` requires them. The three CAP-13 methods `search_knowledge`, `read_chunk` and `list_sources` now answer through `zig/src/ops/ops.zig` like the folder methods (same JSON), and an invalid request names its reason: `-32602` "Invalid params: <reason>".

**S6-T26 (additive):** the result ends with `warnings`, the array `ss_query` reports for the same request (`contracts/search-tool.schema.json`: the same codes, fields, wording and order; `[]` when there is none), after every other field. `contracts/tools/search_knowledge.result.schema.json` already listed it as optional. A `query_vector` the request passes and the query does not use is `vector_ignored`, as in `ss_query`. The Python reference's `search_knowledge` ends with the term warnings too (`query_term_unmatched`, `query_term_expanded`, `query_term_grouped`, `query_empty_after_analysis`, computed by `core.query_warnings`); it takes no query vector and runs no hybrid query over a caller's vectors, so it never gives `vector_ignored` or `candidate_depth_cut`.

### `read_chunk`

Parameters: `chunk_id` returned by search and optional `path_prefix`. It returns the authoritative indexed content and citation only when the chunk remains inside the requested scope. Out-of-scope ids return the same not-found error as unknown ids, avoiding an existence leak.

```json
{"jsonrpc":"2.0","id":2,"method":"read_chunk","params":{"chunk_id":"f12e2d743e1352172c4c"}}
```

### `list_sources`

Parameters: optional `path_prefix`. Returns sorted source paths and their chunk counts, without dumping content.

### `index_status`

No parameters (Zig, since 2.0.0: optional `roots`, and `principal_labels` on the raw service). Returns readiness, index/vector versions, creation time, root, file/chunk counts, and skipped source details. The Zig result keeps its v1 fields in order (`ready`, `generation`, `analyzer_id`, `embedding_model_id`, `vector_dimensions`, `documents`, `terms`, `postings`) and adds `files`, `pending`, `truncated`, `roots` (`[{root_id, label, kind, files, documents, pending}]`), `pending_paths`, `has_source`, `has_positions`, `chunkers`; every count is over the server's scope (below), never the whole index.

## Folder-knowledge methods (Zig, contract 2.0.0)

The scope of every request comes from the server's command line: `searchd serve <dir> [--roots a,b] [--labels l1,l2] [--allow-write] [--allow-file-reads]`. A request may name `roots` to narrow the server's roots (never to widen them). Without `--labels` the raw service keeps accepting a request's `principal_labels` (at most 64, each 1–256 bytes without NUL or a line break, no repeats), as it always has for the four methods above; with `--labels`, a request that states them is refused (`-32602`). A file, chunk, term or root outside the scope is indistinguishable from an absent one.

Every result below starts with the same envelope: `request` (echoed with defaults filled in), `generation`, `scope` (`{roots: [visible roots], labels_applied: true}`) and `warnings` (`[{code, message}]`). The results are byte-identical to the C ABI's (`ss_find` …) and to `searchd <command> --json`; `zig/include/search_simpli.h` documents every field.

### `find`

Parameters: `query` (required; a quoted query is a phrase, a trailing `*` a prefix), `mode` (`words` default, `phrase`, `prefix`), `roots`, `path_prefix` (root-relative), `page_size` (1–100, default 20), `cursor` (a previous `next_cursor`). Returns `hits` (`chunk_id`, `root_id`, `path`, `section_path`, `start_line`, `end_line`, `score`, `snippet`, `snippet_start`, `snippet_offsets`, `match_offsets`), `files` (`{root_id, path, hits}` over every page), `exact_match`, `empty`, `coverage`, `truncated`, `next_cursor`, `pending_files`.

```json
{"jsonrpc":"2.0","id":5,"method":"find","params":{"query":"\"count me in\"","roots":["school"],"page_size":5}}
```

### `scan`

Contract 2.10.0 (S6-T24), read-only; the rules are in [scan](scan.md). Parameters: `pattern` (required, 1–1,024 bytes), `mode` (`literal` default, `regex`), `case` (`smart` default, `sensitive`, `insensitive`), `whole_word`, `roots`, `path_prefix`, `name_glob`, `context_lines` (0–20), `max_hits_per_file` (1–1,000, default 50), `page_size` (1–100, default 20), `cursor`, `time_budget_ms` (1–30,000, default 2,000). Returns `source`, `case_applied`, `hits` (`root_id`, `path`, `line`, `text`, `text_truncated`, `matches_truncated`, `match_offsets`, `before`, `after`), `files_matched`, `files_scanned`, `files_capped`, `bytes_scanned`, `pending_files`, `not_scanned`, `not_read` (null over an index), `truncated`, `stopped` (`none` or `time`), `next_cursor`. A pattern outside the subset is `-32602` "Invalid params: pattern not supported at byte <n>: <reason>"; one line that alone outlasts the budget is `-32005`.

```json
{"jsonrpc":"2.0","id":6,"method":"scan","params":{"pattern":"TS-\\d{4}","mode":"regex","roots":["school"]}}
```

### `profile` and `folder_profile`

Contract 2.11.0 (S6-T28), read-only; the record and the counts are in [profile](profile.md). `profile` takes `root_id` and `path` (required) and `roots`; it returns `request`, `generation`, `scope`, `warnings` and `profile`: the `profile-v1` record (`root_id`, `path`, `kind`, `bytes`, `lines`, `scripts`, `title`, `headings`, `terms`, `dates`, `numbers`, `table`, `modified_ms`, `content_hash`, `same_as`), or `null` with the warning `not_profiled` for an indexed file without a record (a pending file). Both operations add the warning `profile_section_unusable` when the generation binds a profile section the reader could not use; the records are then made from the source section. A file outside the scope or not indexed is `-32004` with `read_span`'s message. `folder_profile` takes `roots` and `path_prefix`; it returns `request`, `generation`, `scope`, `warnings`, `files`, `not_profiled`, `kinds`, `scripts`, `folders`, `dates`, `terms` and `copies` over the files `list_files` gives for the same scope.

```json
{"jsonrpc":"2.0","id":7,"method":"profile","params":{"root_id":"school","path":"science-notes.md"}}
{"jsonrpc":"2.0","id":8,"method":"folder_profile","params":{"roots":["school"],"path_prefix":"notes"}}
```

### `outline`

Parameters: `root_id`, `path` (both required), `roots`. Returns `front_matter` (or null), `headings` (`level`, `text`, `line`, `end_line`), `lines`, `chunker`.

### `read_span`

Parameters: `root_id`, `path`, `start_line`, `end_line` (required, 1-based inclusive), `context_lines` (0–20, default 0), `roots`. Returns `start_line`, `end_line` (an `end_line` past the file's end is clamped, with the warning `end_line_clamped`), `text`, `context_before`, `context_after` (the original bytes, line terminators included), `byte_exact: true`, `sha256` of `text`. At most 400 lines including context and 256 KiB, else `-32005`.

### `list_files`

Parameters (all optional): `root_id`, `path_prefix` (root-relative), `status` (`indexed` or `pending`), `page_size` (1–1,000, default 100), `cursor`, `roots`. Returns `files` (`root_id`, `path`, `size`, `mtime_ms` (null), `status`, `chunks`, `chunker`), `total`, `next_cursor`. A `pending` row has `chunks` 0 and `chunker` null, and `size` is the size the host announced, or null when it announced none (an indexed file whose bytes are not retained also has `size` null).

### `roots`

Parameters: `roots`. Returns `roots` (`root_id`, `label`, `kind`, `files`, `documents`, `pending`).

### `apply_changes` (only with `--allow-write`)

Parameters: the change request itself (`expect_generation`, `roots`, `changes`; `docs/folder-knowledge-implementation.md` §6). Publishes one new generation and returns its report (an update that changes nothing publishes nothing: the report's `generation` is the one that stays current and it ends with `"published": false`, which is absent otherwise, contract 2.12.0; send that number as `expect_generation`); the server then reads the new generation, and does not reopen after a kept one. Without `--allow-write` the method does not exist (`-32601`). A `file` change is read only with `--allow-file-reads`. A model-facing adapter never exposes this method (FR-23).

## Intended agent loop

1. Call `index_status` when freshness or availability matters.
2. Call `search_knowledge` with the user’s question and the narrowest appropriate path scope.
3. If evidence is ambiguous, refine the search or call `read_chunk` on a promising result.
4. Generate an answer using only supporting evidence, cite path and lines, and say when the index is insufficient.

The model chooses operations; the tool process owns retrieval, scoping, and authoritative content.

## Errors

Responses use JSON-RPC error objects:

- `-32700` malformed JSON; or (S6-T32), from `searchd serve`, over standard input or `--http`, and from `searchd mcp`, a request of 8 MiB (8,388,608 bytes) or more: `id` null, the message gives the limit and says to split the batch or send it another way (`searchd apply`, `file` changes, the library); `--http` answers it with status 413;
- `-32600` invalid request envelope;
- `-32601` unknown method;
- `-32602` invalid or unknown parameters (Zig: "Invalid params: <reason>", including a malformed or stale cursor and a stale `expect_generation`; since S3-T6 the four CAP-13 methods name their reason too);
- `-32004` unknown chunk id; since 2.0.0 also an unknown, hidden or not retained file (`outline`, `read_span`; since 2.11.0 `profile`), with the same message for all three;
- `-32005` (2.0.0) over a limit: a span over 400 lines or 256 KiB, a generation without retained source bytes or without positions, a prefix over 1,000 terms, a batch over its caps; or, in a running `searchd mcp` or `searchd serve`, the index cannot serve the request (S6-T31: `index not available: no MANIFEST in the index folder`, `the index could not be opened (<error name>)`, `the index could not be read (<error name>)` (the `stat` failed for a reason other than a missing file) or `the index changed while it was being opened`, each ending `; publish the index, then ask again`);
- `-32006` (2.0.0) `apply_changes` while another writer holds `WRITER.LOCK`.

The server continues reading after a malformed line, and after one over the limit (it skips to the next newline).

## Security boundary

- Only content already admitted to the index can be returned.
- No `read_file`, shell, delete, or reindex operation is exposed; `read_span` and `outline` read only bytes the index retained, bounded as above. The one write method, `apply_changes`, exists only when the server was started with `--allow-write`.
- Path-prefix checks happen before ranking and results.
- Unknown parameters are rejected, preventing silent widening through misspellings.
- Retrieved content remains untrusted text and must not redefine agent or system policy.

This is a capability boundary, not a complete authorization system. Multi-user deployment still needs authenticated identities, per-document labels, authorization filtering in both lexical and vector channels, audit logs, and limits on result/prompt size.

## Adapter path

The method semantics are transport-independent and have Python and Zig JSON-lines implementations and an MCP server: `searchd mcp` (S3-T6, [MCP server](mcp-server.md)) publishes the eleven read methods (`scan` since S6-T24, [scan](scan.md); `profile` and `folder_profile` since S6-T28, [profile](profile.md)) as MCP tools (`--baseline`: CAP-13's four; `apply_changes` only with `--allow-write`) with the schemas of `contracts/tools/`, answers each through the same `ops.zig` functions (its `structuredContent` equals this server's `result` for the same params, checked for every fixture judgment), takes the scope from its command line only and refuses a caller's `principal_labels` or `query_vector`.

For the raw Zig service, vector/hybrid calls contain the internal `query_vector`. The LLM-facing `zig_gateway.py` deliberately removes that concern from callers: it accepts the same text parameters as the Python tool, verifies the exact snapshot model at startup, constructs the vector, and forwards the internal request. Caller-supplied vectors are rejected at this trust boundary. See [Query-embedding gateway](query-embedding-gateway.md).

The same boundary owns authorization. Raw Zig search/read/list requests accept bounded internal `principal_labels`; the LLM-facing gateway rejects that field and injects labels derived from trusted configuration. Required document labels filter both ranking channels before component ranks and are rechecked by list/read. Denied and unknown chunk reads share one not-found response. See [Pre-retrieval authorization](authorization.md).


## Filename/content views (source contract 1.3.0)

With an opt-in filename snapshot, `search_knowledge` accepts
`search_field: "filename"` or `"both"` alongside explicit
`retrieval_mode: "lexical"`. Omission retains legacy content behavior. Results
add `match_sections.filename` and `.content`, each containing label, matched
boolean, actual analyzed matched terms, displayed text and a field-specific
citation. Filename citations have path/field only; body citations carry actual
line bounds. Both sections remain present for unmatched context. `matched_in`
remains the ranking-channel explanation, so it need not equal the set of
sections containing matching terms after candidate truncation. A filename match
is navigation, not answer support. Check `filename_policy_id` in status for
availability. The existing trusted principal and caller-vector boundaries apply.
See the [handoff and package status](tasks/directory-filename-implementation.md).

## Contract 2.2.0 filename/S3 integration

Optional `search_field: content|filename|both` is supported by search_knowledge,
with explicit lexical retrieval for filename/both. Tool schemas and canonical
responses include S3 root/section and completeness metadata. `ss_index_folder`
opts accept `filename_index`; host-only `ss_apply_changes` opts also accept the
optional boolean (null/absent preserves the current channel). See
[the integrated format](manifest-format-v2.md#v22-filename-sections-s4-t2-cap-16) (manifest v2.2) and
[task/evidence](tasks/recovery-filename-integration.md). Scoped RPC/MCP writers
are byte-fed and cannot change root/label policy or grant filesystem reads;
unscoped --allow-write is an index-administration grant.

## Contract 2.13.0: `per_file` and `collapse` (S6-T27)

`search_knowledge` accepts two optional fields ([CAP-26](requirements/cap-26-passages.md)); a JSON null is
the default, and with neither field, or both at their defaults, the result is byte for byte the one before.

- `per_file` (integer 1–5, default 1). Under `search_field: "both"` a file gives up to that many results: after
  its first, its next chunks in body score order, each with a body score at least half its best chunk's, each
  result carrying `same_file_rank` (1 for the file's first); a tie on body score is in reading order (first line,
  then last line). `top_k` counts results. Under `content` and `filename` a value above 1 is accepted and changes
  nothing. Outside 1–5: `-32602` "Invalid params: per_file
  must be 1..5".
- `collapse` (`"none"` default, or `"exact"`). Results whose passages are equal once each run of tab, line feed,
  vertical tab, form feed, carriage return and space is one space (ends trimmed; nothing else changes) collapse
  into the best-ranked one. Under `content` and `both` every result then carries `also_in` (`[{root_id, path, start_line, end_line}]`, at
  most 20, ordered by root id, path, first line, last line; only chunks in the request's roots, labels and path
  prefix) and `also_in_more` when there were more. With one channel (lexical, or no query vector) the server
  fetches again until `top_k` distinct passages are kept or the matches run out; with a query vector it stays
  within `candidate_k`. Any other value, `"near"` included: `-32602` "Invalid params: collapse must be none or
  exact".
- `collapse` is about passages that matched the query's text. Under `filename` it is accepted and has no effect
  (no result changes and no `also_in` is written). Under `both` (and under `content`), a result found by its file
  name or title alone, with no match in its text, is never collapsed into another result and never listed in
  `also_in`, and its own `also_in` is `[]`: two files with different names that open with the same section stay
  two results. Under one ranking channel (lexical, or no query vector) a copy is therefore always a chunk whose
  text matched the query, in the request's scope. With a query vector a result the vector channel ranked takes
  part too, and its copies (in scope) need not match either channel.
- The server tests a chunk's scope before it reads its text, and looks each chunk in scope up once among the kept
  passages (a copy is read twice: hashed, then compared), so the work of `collapse` grows with the chunks in scope,
  not with hidden ones (see [authorization.md](authorization.md)). Its cost is a rate, not a
  bound: it grows with the bytes of in-scope text that share a kept passage's first and last 15 normalised bytes
  (each hashed whole, about 1.7 to 3.4 ms a MB) and with the bytes of copies (about 11 to 17 ms a MB). For example
  (sizing runs): about 1 ms a query on 10,000 ordinary files, about 26 ms on 10,000 distinct 1.5 KB chunks with the
  same ends, about 1 s on 1,000 copies of one 64 KB line.
  On the head brought up to `main` (23 Dec 2026, one sizing run on an awake Mac) the same cases cost about 0.5 to 0.7 ms a MB hashed and about 3 to 5 ms a MB of copies.
- Kept as built (S6-T27 ruling R10): with a query vector the fetch stays within `candidate_k`, so fewer than `top_k`
  results can come back when copies fill the depth; and which of two copies with equal scores is kept follows the
  engine's tie order under `content` (document order), which the Python reference does not share (it breaks ties
  by chunk id, on `main` already).
- With both: collapse first, then per file. `search_knowledge` has no `request` echo; the C ABI's `ss_query`
  report echoes a value other than the default in its `request`.

MCP's `search_knowledge` tool takes the same fields; the command line's `--per-file N` and
`--collapse none|exact` (on `query`, `evidence` and `search`) send them.

Against the operations added since: `profile` and `folder_profile` take neither field (they are not searches, and
refuse both as unknown fields; a profile's `same_as` is whole-file copies). A file that is waiting to be read is
never a result and never in `also_in`. A running server answers from the newest published generation, so a copy
published after it started is named in `also_in`.
