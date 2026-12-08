# Loaded Zig engine API

Status: implemented in `zig/src/core/engine.zig`.

## Open

`Engine.open` accepts one already loaded `publication.LoadedSnapshot` plus caller-owned workspaces for:

- decoded documents and citation metadata;
- aligned vectors;
- term entries;
- postings;
- document lengths.

It revalidates manifest/section coherence, decodes `HYBSEG01` and `HYBLEX01`, checks shared document counts, and retains generation, analyzer id, and embedding model id.

All returned slices borrow the manifest, section, and workspace buffers. There is no hidden allocator or global mutable index state.

## Query

`Engine.query` accepts:

- query text;
- a query vector supplied by the model/inference boundary;
- caller-owned dense lexical-score and result workspaces;
- top-k, candidate depth, RRF, and BM25 options.

It scores lexical candidates from persisted postings, exact semantic similarity from persisted vectors, applies independent candidate ranks, fuses with RRF, and returns deterministic ranked results.

## Evidence

`Engine.evidence(result)` joins the ranking explanation with stored chunk content and citation metadata. This narrow evidence object is suitable for a CLI, JSON tool, MCP adapter, or local HTTP service.

## Verified restart path

The integration test performs the complete sequence:

```text
documents + vectors + citations
  -> document/vector segment
  -> postings build
  -> lexical segment
  -> generation manifest
  -> filesystem publication
  -> load current generation
  -> open Engine
  -> BM25 + cosine + RRF query
  -> cited evidence
```

The expected hybrid passage is returned with its path, line span, content, and both component ranks.

## Remaining adapter work

The engine API is synchronous and in-process. `SearchOptions` now carries principal labels that filter persisted document requirements before component ranks. It does not call an embedding model, authenticate the principal, provide label-aware BM25 corpus statistics, or manage a pool of snapshot readers. Those concerns belong around or beneath this persisted query boundary as described in `docs/authorization.md`.

## C ABI (ADR 0002, `docs/tasks/S1-T0.md`)

Status: implemented in `zig/src/interfaces/abi.zig`; header in `zig/include/search_simpli.h`; conformance harness in `zig/tests/abi_test.c` (`zig build test-abi`).

`abi.zig` is a thin C wrapper around `Engine`/`Service`, not a second implementation: `ss_query`'s JSON is written by the same function the JSON-RPC service uses (`rpc.writeSearchResultValue`), and `ss_evidence`'s per-chunk JSON is written by the same function `read_chunk` uses (`rpc.writeChunkFields`). This is what lets `zig build test-abi` assert its result is byte-for-byte identical to a captured JSON-RPC response for the same request, rather than merely "close." Since contract 1.2.0 (S2-T4) `ss_query` appends `warnings`, `request` and, with `"profile": true`, `profile` after the shared fields (`rpc.writeSearchResultValueWith`, `zig/src/ops/report.zig`); the JSON-RPC response does not carry them, and with those three top-level keys removed the two are byte-identical.

#### `query_text` must be valid UTF-8 (S2-T11)

`ss_query` checks `query_text` as UTF-8 before any analysis, for every analyzer and retrieval mode. Invalid text (a byte that cannot start a sequence such as `0xFF`, `0xFE` or a lone `0x80`; a truncated or overlong sequence; an encoded surrogate) returns `NULL` and `ss_last_error()` reads `ss_query: query_text is not valid UTF-8 (SS_ERR_INVALID_ARGUMENT)`. `ss_query` returns a pointer, so the class is named in the message rather than returned as a number. Before this check an `analyzer-v2` snapshot looped forever on such a query (the NFC pre-check walked unvalidated bytes), and an `ascii-alnum-v1` snapshot answered with a report whose `query` was a JSON byte array, which `contracts/search-tool.schema.json` (`query: string`) rejects. `nfc.normalize` now validates too, so the analyzer ends on any byte string. The contract is unchanged: this is an error on an input that was never valid. `searchd query` and `searchd evidence` print `searchd: invalid value for query text (not valid UTF-8)` and exit 2 (a usage error); `searchd serve` answers a JSON-RPC error (`-32700` when the line itself carries invalid UTF-8, `-32602` otherwise) and keeps serving.

#### What a valid vector is (S2-T13)

A query vector or a stored document vector is valid when every component is finite (no NaN, no infinity) and its L2 norm is a finite `f32`: the sum of squares, accumulated in `f32`, does not overflow, which in practice means a norm below about 1.8e19. The all-zero vector is valid (its cosine is 0). `ss_query` rejects an invalid query vector in `vector` and `hybrid` mode (and in the default, `hybrid`) by returning `NULL` with a one-line `ss_last_error()` message (the JSON-RPC `search_knowledge` answers `-32602` "Invalid params", as for its other vector errors); `ss_import_json` and `searchd import-json` reject a document vector that is invalid with `SS_ERR_INVALID_ARGUMENT` (`VectorNormNotFinite`) and publish nothing. `lexical` mode (and a snapshot with zero vector dimensions) never reads the vector, so it does not validate it and still reports `vector_ignored`. Folder indexing (`searchd index`, `ss_index_folder`) never stores vectors, so it has nothing to check. The cosine itself is overflow-safe: it uses the original `f32` arithmetic whenever the sums of squares, the dot product and the denominator are finite (every ordinary embedding, bit for bit), and recomputes in `f64` otherwise, so a snapshot written before this check never produces a NaN score. This is not a contract change: the rejected inputs never had a defined result.

#### `ss_query` diagnostics (contract 1.2.0)

`warnings` is always present. Per retrieval mode: `query_term_unmatched` and `query_empty_after_analysis` are produced in `lexical` and `hybrid` only (vector mode does not use the words, and no longer looks them up). `query_term_unmatched` carries the analysed query term (lowercased under `ascii-alnum-v1`, folded under `analyzer-v2`), once per distinct term, with one message ("the term was not found in the searched files") whether the word is in no chunk or only in chunks outside `path_prefix` or without the caller's labels, so the report cannot be used to test which hidden files hold a word (`docs/authorization.md`). `vector_ignored` when a vector was passed and `retrieval_mode` is `lexical` or the snapshot has zero vector dimensions. `candidate_depth_cut` only when the cut can change the list: in `hybrid` mode when both channels produced candidates (hybrid on a snapshot without vectors is one channel), or whenever `candidate_k < top_k` (which `ss_query` rejects). Array order: `query_empty_after_analysis`, the unmatched terms in query order, `vector_ignored`, `candidate_depth_cut`. `request` echoes `analyzer_id`, `retrieval_mode`, `top_k`, `candidate_k` and `path_prefix` as used. Since contract 2.8.0 (S6-T5, [CAP-22](requirements/cap-22-field-warnings.md)) the warnings are also computed under `search_field` `both` and `filename`: under `both` they are `content`'s for the same request, except that a word a visible file name holds is not `query_term_unmatched`; under `filename` the only term warning is `query_term_unmatched`, for a word no visible file name holds. Since S6-T26 the same `warnings` array, for the same request, is also the last field of `search_knowledge`'s result on the JSON-RPC service (stdio and HTTP) and MCP, and of the command line's `--json` outputs (`query`, `evidence`, `search`); without `--json` the command line prints one line per warning on stderr, `warning: <code>: '<term>': <message>`, its stdout unchanged. `request` and `profile` stay `ss_query`'s. `profile` (opt-in) gives `tokenize_us` (analysis and term lookup), `score_us` (matching and candidate selection), `rank_us` (fusion and result rows), `serialize_us` (writing the report up to `profile`) and `matched_chunks` (in-scope chunks holding any query term; hidden chunks are not counted); with profile off no clock is read.

### Functions

| Function | Summary |
|---|---|
| `ss_version()` | Returns `contracts/CONTRACTS_VERSION` (e.g. `"2.0.0"`), baked in at build time via a `build.zig`-generated `build_options` module (`@embedFile` cannot reach outside `zig/`'s module package). |
| `ss_open(dir)` | Opens a published snapshot directory into freshly allocated workspaces; returns an opaque handle or `NULL`. |
| `ss_close(handle)` | Frees a handle's workspaces. |
| `ss_status(handle)` | JSON with the same fields as JSON-RPC `index_status`'s `result`: the v1 fields, then (2.0.0) `files`, `pending`, `truncated`, `roots`, `pending_paths`, `has_source`, `has_positions`, `chunkers`, all over the default scope (every root, no principal labels). |
| `ss_query(handle, text, vec, dims, k, opts)` | JSON identical to `search_knowledge`'s `result` for an equivalent request (without the item `root_id`/`section_path` and result `truncated`/`pending_files` the RPC and MCP servers add since S3-T6), followed since contract 1.2.0 by `warnings`, `request` and (opt-in) `profile`; see below. `opts` is a JSON object: `retrieval_mode`, `candidate_k`, `path_prefix`, `principal_labels`, `profile`, and (2.0.0) `roots` (all optional). |
| `ss_evidence(handle, ids)` | Looks up stored chunks by id through the scope (`{"ids": [...], "path_prefix": ..., "principal_labels": [...], "roots": [...]}`); returns a JSON array, one entry per id, in `read_chunk`'s shape (plus, since 2.0.0, `root_id`, `section_path`, `neighbours`) or `{"chunk_id": "...", "found": false}`. |
| `ss_import_json(dir, bytes)` | Validates and publishes neutral interchange JSON, exactly like `searchd import-json`; returns the generation or a negative `ss_error_code`. The payload's `generation` must be above the highest generation `dir` has any trace of, or it returns `SS_ERR_INVALID_ARGUMENT` with `ss_last_error()` `ss_import_json: StaleGeneration: …` naming that floor, and nothing changes but, in a directory with no `WRITER.LOCK` yet, an empty one created by taking the lock (S6-T21, [decision 0004](decisions/0004-callers-generation-number.md)). `analyzer_id` is `"ascii-alnum-v1"` (ASCII) or, since contract 1.1.0, `"analyzer-v2"` (Unicode; the same index `searchd index` builds from the same chunks). |
| `ss_index_folder(dir, folder, opts)` | Indexes a folder exactly like `searchd index` (S1-T3); returns the report JSON. Since contract 2.9.0 it reads every file whose bytes are text and the report gives `not_read`, the files not read by kind; see below. |
| `ss_find(handle, request)` | 2.0.0: the search box (`find`, implementation §8): words, phrase, prefix; hits with root, path, section, lines, snippet and offsets; per-file counts; generation-bound cursors. |
| `ss_outline(handle, request)` | 2.0.0: one file's headings and front matter. |
| `ss_read_span(handle, request)` | 2.0.0: lines of one file byte for byte, with context; at most 400 lines and 256 KiB. |
| `ss_list_files(handle, request)` | 2.0.0: the visible indexed and pending files, paged. |
| `ss_roots(handle, options)` | 2.0.0: the visible roots and their file, document and pending counts. |
| `ss_apply_changes(dir, changes, opts)` | 2.0.0: publishes one generation from host-fed changes (implementation §6), exactly like `searchd apply`; returns the report. |
| `ss_free(ptr)` | Frees a pointer returned by any function above that returns JSON. |
| `ss_last_error()` | Thread-local diagnostic string for the most recent failure on the calling thread. |

Every function is documented in full in the header, including exact JSON shapes, bounds (`top_k` 1-100, `candidate_k` up to 10,000), and thread-safety (concurrent reads on one handle are safe; `ss_close` is not).

### Contract 2.0.0: folder knowledge (S3-T4)

The six new functions take (or, for `ss_apply_changes`, write) the same request objects the RPC server's methods take, and return the same JSON: one implementation, `zig/src/ops/ops.zig`, serves the C ABI, `searchd <command> --json` and `searchd serve`. Every read result starts with the envelope `request` / `generation` / `scope` / `warnings`. The ABI's caller is the host app, trusted with the scope: each request may name `roots` and `principal_labels`; a hidden file, chunk, term or root reads exactly like an absent one, and BM25 counts over the visible scope. A failure returns `NULL` and `ss_last_error()` reads `"<function>: SS_ERR_<CODE>: <reason>"`, so a caller branches on the code name: `SS_ERR_INVALID_ARGUMENT` (a malformed request, an unknown field, a stale cursor or `expect_generation`), `SS_ERR_NOT_FOUND` (an unknown, hidden or not retained file), `SS_ERR_CAPACITY` (span or batch limits, a generation without retained source bytes or positions, a prefix over 1,000 terms), `SS_ERR_IO` (another writer holds `WRITER.LOCK`). The ten earlier functions keep their signatures; `ss_status` and `ss_evidence` only add fields after their 1.x output (which stays a byte prefix), and `ss_status` counts over the default scope instead of the whole index. The handle now also holds the generation's roots, statistics groups, the source section (path index and a sparse line index, one checkpoint per 256 lines) and position tables; a lost or damaged source section does not fail `ss_open`, only `ss_read_span`/`ss_outline` (`SS_ERR_CAPACITY`). `zig/tests/abi_test.c` checks each new function with its error paths (22 checks). The Dart binding (`find`, `outline`, `readSpan`, `listFiles`, `roots`, static `applyChanges`) refuses a library without these symbols with `ContractsVersionMismatchException`.

### Contract 2.9.0: which files are text (S6-T23)

A walk (`ss_index_folder`, `searchd index`, `--update`, `searchd search`) reads a file when its bytes are text under `text-sniff-v1` ([decision 0005](decisions/0005-which-files-are-text.md), [CAP-24](requirements/cap-24-which-files-are-text.md)), with any extension or none, not only when its extension is one of 19; a file of one of those 19 is not sniffed and is read as before (valid UTF-8 decides, a NUL or control bytes notwithstanding). A path no record can hold (a carriage return or line feed in a name) is counted, not a failure of the whole walk. `ss_index_folder`'s report gains `not_read`, an object after `unreadable_paths` counting the files not read by kind (`archive`, `audio`, `bad_name`, `binary`, `database`, `document`, `font`, `image`, `program`, `video`; non-zero kinds only, in that order; `{}` when none), without paths; `searchd index` prints its total as ` not_read=N` on its line and the object under `--update`; `searchd search`'s stderr line gains `not_read=`. A generation a walk publishes carries `"readable":{"id":"text-sniff-v1","head_bytes":8192,"control_share_max":0.01}` in its manifest meta; readers ignore it. No request field, signature, error code, tool schema or index format version changes; `ss_apply_changes` reads what the host names, as before. An index built before 2.9.0 opens unchanged and takes the newly readable files at its next update. The Dart `IndexFolderReport` gains `notRead` (`{}` from an older library).

### Allocation and errors

Every returned JSON string comes from the C allocator (`malloc`/`free`); `ss_free` is exactly `free()`, with no bookkeeping table. A handle's decoded snapshot (S6-T34) and the working memory of a write (S6-T33) are pages the library maps itself and returns to the system at `ss_close` and when the write returns, so `malloc` statistics do not count them. **An open handle holds the decoded dictionary and posting lists and maps the documents and lexical section files read-only instead of reading them** (S6-T35; macOS arm64, physical footprint after `ss_open` in a fresh process): 211.5 MiB at 24,000 small text files of invented words with a number (almost every term occurs once: the case that holds most; 299.3 MiB before the mapping), 29.5 MiB at 24,000 files of Zipf-weighted words, as in text (91.1 before), 344.4 MiB at 2,000 files of 20 to 60 KB (488.5 before). It still grows with the index (0.43 MiB per MiB of section files on the text-like corpus, 2.3 on the term-heavy one: the dictionary grows with the number of distinct terms), a host that writes while a handle is open pays that and the write's peak, and the mapped pages are counted in the resident size `ps` shows, not in the physical footprint (measured on macOS; not on a phone, Linux or Android). **A scoped open maps, and must be closed** (S6-T35): `ss_open`, `searchd serve` and `searchd mcp` (and the CLI's scoped commands, `snapshot_open.openScoped*`) map the two section files and `ss_close` (`snapshot_open.close`) unmaps them, so a host that does not close leaks the mappings and the address space until its process ends; the one-shot open (`snapshot_open.open`, used by `searchd query` and `searchd evidence` for a content question) has no `close` and reads the sections instead. A mapping the system refuses for any reason is not an error: the open reads that section as before. **Files under a mapping must not change.** Never let anything rewrite, truncate, restore or sync an index's files in place while a handle is open (close it first; a sync or backup tool must be pointed away from a live index folder or work on a closed one; keep the index on storage that stays): on Linux and Android a truncation can end the process with a bus error and a rewrite in place may be read as changed bytes the checksum never saw (from POSIX and the Linux manual, not measured); a read error of the storage ends the process (from the mapping's semantics; not measured), also inside `ss_open`, where it used to be an error; on macOS one measurement of a truncation and a same-length rewrite changed no answer, and under memory pressure the outcome was not measured. On a phone, under a file protection class that locks with the screen, a handle open at the lock may end the process at its next read (not measured). The engine itself never changes a file under a mapping ([generation lifecycle](generation-lifecycle.md)). **What reading through a mapping costs:** a query that returns much text copies it from mapped pages; measured, the validator's 20 longest answers per set (15.9 to 387 KB) moved by between -0.8 % and +0.5 % at the median, and one probe of a query returning ten chunks (14,086 bytes, 0.25 ms) gave +2 to 4 %; the cause was not isolated. Under memory pressure the system may drop mapped pages and a later query faults them back: +1 ms on a 31 ms pass of 200 queries with the file cache warm (measured by remapping the pages), the storage's read time with a cold cache (not measured). `ss_close` twice on one handle, or any call on a handle after `ss_close`, is undefined, as it always was; since the handle's pages are unmapped at close it now usually faults, where it used to abort in `free` or read stale memory. There is no global mutable engine state: `ss_last_error()` is a thread-local diagnostic (like `errno`/`strerror`), not part of any handle. Pointer-returning functions return `NULL` on failure; `ss_import_json` (the one integer-returning function) returns a negative `ss_error_code` (`SS_ERR_INVALID_ARGUMENT`, `SS_ERR_IO`, `SS_ERR_CORRUPT_SNAPSHOT`, `SS_ERR_CAPACITY`, `SS_ERR_OUT_OF_MEMORY`, `SS_ERR_NOT_FOUND`, `SS_ERR_INTERNAL`). Either way, `ss_last_error()` names the reason.

**What one `ss_apply_changes` call costs, and its cap.** The library refuses more than 10,000 changes in one call (`SS_ERR_CAPACITY`, "N changes is over the 10000-change batch cap", N being the count; the header says the same at `ss_apply_changes`): a host with more files makes more calls. A fresh build's peak (S6-T36; macOS arm64, a Python host, the highest footprint over the footprint at the start of the call, text of a 40,000-word vocabulary each word followed by a number so that nearly every token is a new term) is about 13 times the text handed in: 10,000 files of 1 to 3 KB (19.1 MiB) 241 to 253 MiB (384 to 399 MiB before the change), one file just under 10 MiB 129 to 144 MiB (194 to 219 before), 2,000 files of 20 to 60 KB (75.5 MiB) 878 to 898 MiB (1,450 to 1,464 before); the ranges hold every run taken, and "before" is the library's runs on 0.13.4 and the earlier runs on 0.13.3 (the same fresh-build code). On text with natural word frequencies it is about 8 times. The peak still follows the size of the batch, so a host bounds the text it hands to one call; the host's own copy of the request (the base64 of the text, 1.33 times it) is not in these figures.

### Library builds (`zig build lib`)

Static and shared `search_simpli` libraries for `aarch64-macos`, `aarch64-linux-android`, and `x86_64-linux`, installed under `zig-out/lib/<target>/`. `aarch64-macos` and `x86_64-linux` link against Zig's own bundled libc; `aarch64-linux-android` has none, so it needs the Android NDK's sysroot, wired in through the `SS_ANDROID_NDK` environment variable (`build.zig`'s `androidLibcFile` writes a `--libc` paths file pointing at `$SS_ANDROID_NDK/toolchains/llvm/prebuilt/<host>/sysroot`, API level 29). Without `SS_ANDROID_NDK` set, the Android artifacts are skipped (with a warning) and the other two targets still build. Measured sizes are in `docs/tasks/S1-T0.md`'s Report.

### C ABI conformance harness (`zig build test-abi`)

`zig/tests/abi_test.c` publishes the same three-document demo as `searchd init-demo` through `ss_import_json`, opens it with `ss_open`, and checks `ss_status`/`ss_query`/`ss_evidence` byte-for-byte against JSON captured from a real `zig build run -- init-demo` + `serve` session (pasted in `docs/tasks/S1-T0.md`'s Report; for `ss_query` that golden is compared after removing the three 1.2.0 keys, and the keys are checked separately), plus several error paths (missing directory, malformed interchange JSON, out-of-range `top_k`, mismatched vector dimensions). Since 2.0.0 the `ss_status` and `ss_evidence` goldens are byte prefixes followed by the new fields, and six more checks cover `ss_apply_changes`, `ss_find`, `ss_outline`, `ss_read_span`, `ss_list_files` and `ss_roots` (with `roots` in `ss_query`/`ss_evidence`) on an index published through `ss_apply_changes`, each with its refusals.

### Dart loader and app bundles (`docs/tasks/S1-T10.md`)

`bindings/dart/search_simpli/lib/src/library_loader.dart` is the only description of how the Dart package finds the library; this paragraph and the package README keep it in step. After the `SEARCH_SIMPLI_LIBRARY_PATH` override (which always wins) and Android's bare-name open, there are two orders. Inside a macOS app (`Platform.resolvedExecutable` sits directly in `*.app/Contents/MacOS/`) only `<executable dir>/../Frameworks/libsearch_simpli.dylib` is tried, as an exact path; no bare name, a missing file is a `StateError` saying the app did not ship the library, and a file that exists but cannot be opened is one saying it was found but could not be opened (with the underlying error). In a development checkout (macOS and Linux) the order is the package-config root's `native/<platform>/` copy, the cwd- and script-relative `native/` candidates, and then the bare name last, as the fallback for a system-installed library (on Linux the order is exact: first `<executable dir>/lib/libsearch_simpli.so`, then the package copy, then the cwd- and script-relative candidates, then the bare name). Inside an app only the shipped copy is ever loaded; in a checkout the package's own copy is preferred, and the bare name is the last fallback. A failed candidate never masks a later one, and the final `StateError` lists every path tried. A sandboxed app must therefore ship the `.dylib` in `Contents/Frameworks`, signed with the app; `tool/bundle_probe.sh` proves this in a real built `.app`, sandbox on and off.
