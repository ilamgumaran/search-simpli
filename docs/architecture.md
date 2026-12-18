# Architecture: one contract, two implementations

## Product invariant

A caller asks a question and receives ranked, cited evidence. Whether that caller is a command-line user, an LLM tool, a skill, or an agent should not change the underlying retrieval behavior.

```text
files/folders -> extract -> chunk -> index -> retrieve -> fuse -> evidence pack -> answer model
                                ^                           |
                                +------ evaluation --------+
```

Generation is downstream of retrieval. This keeps authorization, provenance, relevance testing, and engine replacement understandable.

## Option A: smallest useful local system

Use this for one person or agent, thousands of files, and experimentation.

| Concern | Choice |
|---|---|
| Source | Local directory tree |
| Extraction | UTF-8 text and source formats |
| Chunking | Bounded, overlapping line windows |
| Lexical | In-memory BM25 calculation |
| Vector | Pluggable embedding provider; exhaustive cosine scan |
| Fusion | Reciprocal-rank fusion (RRF) |
| Storage | One replaceable JSON index; content-hash reuse from a compatible prior index |
| LLM boundary | `search_knowledge` evidence envelope |
| Security | Root/path scope plus persisted all-required access labels |

Advantages: inspectable, dependency-free in its base mode, easy to change, with optional PPMI/neural semantics and incremental reuse. Limits: every update that changes something still publishes a complete snapshot (one that changes nothing publishes nothing, since contracts 2.12.0), term data is duplicated, vector scans are linear, and there is no watcher or concurrent-query guarantee in the reference process.

The first synthetic scale run reached 5,000 small one-chunk files in 0.59 seconds without vectors and produced a 3.31 MB JSON artifact. An unchanged build still reads and hashes every file; reuse saves extraction and embedding work but is not a constant-time change detector. Treat these numbers as a local baseline, not a capacity guarantee.

The current Python code implements this option as a behavioral reference.

## As built (10 Dec 2026)

Option B below is the design the Zig engine started from. It is a target, not a description: the engine is not built as Option B says (below, "Where Option B and the engine differ"). This section says what exists, at contract 2.12.0 (`contracts/CONTRACTS_VERSION`); each paragraph points to the document that is kept current for it.

**Structure.** `zig/src/` has three layers ([layers](layers.md); `scripts/check_layers.py` fails when an import breaks the rules): the **core** (`zig/src/core/`: formats, indexing, search, the writer; it knows no interface), **operations** (`zig/src/ops/`: the scoped service and the operations every interface calls, `ops/ops.zig`) and **interfaces** (`zig/src/interfaces/`: `cli.zig` the `searchd` command line, `rpc.zig` the JSON-RPC methods that `searchd serve` answers over standard input/output, or over loopback HTTP with `--http` (the HTTP front end is in `main.zig`), `mcp.zig` MCP (`searchd mcp`), `abi.zig` the C ABI, `main.zig` the entry point). Interfaces and operations reach the core only through its public API ([core-api](core-api.md)). Which JSON the core writes and which operations write is in [layers](layers.md), "What each layer may import". The Python reference (`src/search_platform/`) is a separate implementation that pins behaviour; bindings sit outside `zig/src/`: the Dart package (`bindings/dart/search_simpli/`) calls the C ABI only ([zig-engine-api](zig-engine-api.md)).

**Storage.** An index is a folder of immutable generations. A write publishes a whole new generation, up to seven section files (documents, lexical, source, state and profile, and two for the optional file-name channel) named by a checksummed `MANIFEST`, under an exclusive `WRITER.LOCK`; there is no write-ahead log, delta segment or background compaction ([incremental-indexing](incremental-indexing.md), "What this is not"). What each file is, what a reader does with it and what a host must not do to the folder: [generation lifecycle](generation-lifecycle.md) and [publication recovery](publication-recovery.md). The formats: [manifest](manifest-format-v2.md), [documents](documents-v5-source-v2-format.md), [lexical](lexical-segment-format-v4.md), [source](source-section-v1.md), [state](state-section-format-v3.md), [profile](profile.md).

**Retrieval.** Lexical BM25 over the files a caller may see (path, root and label scope are applied before ranking, [authorization](authorization.md)), with the fusion of a vector channel by RRF when the index holds vectors. An index that `searchd index` or `ss_index_folder` builds holds no vectors, so it answers lexically; vectors come from `import-json` ([README](../README.md)). `searchd search <folder>` answers with no index at all ([direct-search](direct-search.md)).

**The tools an LLM or agent sees.** Twelve MCP tools (`zig/src/interfaces/mcp.zig`, `tools`), each with a request and a result schema in `contracts/tools/`: eleven reads, `search_knowledge`, `read_chunk`, `list_sources`, `index_status`, `find`, `outline`, `read_span`, `list_files`, `scan`, `profile` and `folder_profile`, and one write, `apply_changes`, listed only when the server is started with `--allow-write` (`--baseline` lists the first four only). `searchd serve` answers the same twelve as JSON-RPC methods, and `roots` (`zig/src/interfaces/rpc.zig`). The C ABI has `ss_find`, `ss_scan`, `ss_outline`, `ss_profile`, `ss_folder_profile`, `ss_read_span`, `ss_list_files`, `ss_roots` and `ss_apply_changes`, with the same JSON (`zig/src/ops/ops.zig`). In place of `search_knowledge`, `read_chunk` and `index_status` it has `ss_query`, `ss_evidence` and `ss_status`, in the shapes [zig-engine-api](zig-engine-api.md) gives. It has no `list_sources`. [Tool protocol](tool-protocol.md) and [tool schemas](tool-schemas.md) have every parameter.

**Where Option B and the engine differ.** No write-ahead log and no background compaction (above); no HNSW (the vector channel scans exhaustively; no file under `zig/src/` mentions it); a `searchd`-built index is lexical only; the LLM interface lists twelve tools, not four. The reliability list's structured logs, metrics and tracing are still listed as remaining work in [zig-rpc-service](zig-rpc-service.md).

**The repository root.** What `ls` shows at the root of the repository. The entry points at the root are small wrappers; the code is under `src/search_platform/`.

| Entry | What it is |
|---|---|
| `README.md`, `LICENSE` | The front door; the MIT licence. |
| `CONTRIBUTING.md` | How to build, test and propose a change. |
| `PROJECT-STATE.md` | The dated record of where the project stands. |
| `EXPERIMENTS.md` | The experiment ledger, append-oriented, from July 2026; its last entry is dated 14 Nov 2026. |
| `IMPROVEMENT-BOARD.md` | The shared backlog of candidate work. |
| `zig/` | The engine: `searchd`, the C ABI library, its tests ([zig/README.md](../zig/README.md)). |
| `bindings/dart/` | The Dart package over the C ABI, with the committed native libraries. |
| `contracts/` | The versioned JSON schemas and `CONTRACTS_VERSION`; `contracts/tools/` holds the twelve tool schemas. |
| `docs/` | Design, formats, references, requirements, plans, task files and reviews ([docs/README.md](README.md)). |
| `scripts/` | Checkers that CI runs (`check_layers.py`, `check_requirements.py`, `check_no_home_paths.py`, `check_test_counts.py`), golden-file and corpus generators, and measurement scripts. |
| `tests/` | The Python test suite (the reference, the CLI and server processes, the checkers). |
| `fixtures/` | Small corpora and golden files that the tests and checks read. |
| `skills/folder-knowledge/` | A skill (`SKILL.md`) and an example loop (`example_loop.py`) that answer questions through the read tools. |
| `.github/workflows/` | CI: `checks.yml` and `native-package.yml`. |
| `src/search_platform/`, `src/__init__.py` | The Python reference implementation (`src/__init__.py`: "Source root for the reference implementation"). |
| `search.py` | The reference's command line (`from search_platform.cli import main`); named in the [tool protocol](tool-protocol.md) and used by tests and scripts. |
| `search_platform/` | A compatibility package: `cli.py` wraps `src/search_platform/cli.py` so `search.py` runs from a checkout. |
| `knowledge_tools.py` | The reference's JSON-lines tool process (`src/search_platform/tool_server.py`; [tool protocol](tool-protocol.md)). |
| `zig_gateway.py`, `embed_query.py` | The reference's query-embedding gateway in front of the Zig server, and the one-query embedder ([query-embedding-gateway](query-embedding-gateway.md)). |
| `export_zig.py` | Exports a reference index as the neutral interchange `searchd import-json` reads ([python-zig-bridge](python-zig-bridge.md)). |
| `evaluate.py` | Evaluates retrieval modes against the checked-in judgments ([evaluation](evaluation.md)). |
| `relevance_smoke.py` | The graded-relevance smoke runner, run by the `checks` job; `scripts/relevance_smoke.py` is a wrapper that forwards to it ([relevance-benchmark](relevance-benchmark.md)). |
| `benchmark_scale.py` | The indexing scale benchmark of July 2026 ([scale-benchmark](scale-benchmark.md)). |
| `.gitignore` | The files git leaves out. |
| `benchmarks/` | Result files of the benchmarks above, dated July to October 2026, and a synthetic replay in `benchmarks/semantic-cache/`. |

`evaluate.py`, `zig_gateway.py`, `embed_query.py`, `knowledge_tools.py`, `export_zig.py` and `benchmark_scale.py` have not changed since the first commit (12 Jul 2026). `export_zig.py` is run by `tests/test_interchange.py`, `tests/test_filename_cli.py` and `scripts/import_parity.py`. No test, script or workflow runs the other five. The modules four of them wrap are tested (`tests/test_evaluation.py`, `tests/test_zig_gateway.py`, `tests/test_embedding.py`, `tests/test_tool_server.py`), and `benchmark_scale.py` is self-contained and has no test. Whether those five stay at the root is the maintainer's question.

## Option B: durable single-node Zig engine (the target design, not what was built)

Use this when the corpus, write rate, or latency target outgrows the reference implementation. This is the design written before the engine existed; "As built (10 Dec 2026)" above says what the engine is.

The current Zig exact-query path now uses deterministic in-place `O(n log n)` channel and fused ordering. In the recorded 32-dimensional worst-candidate synthetic run it served 32,000 candidates in 1.69 ms median. The next capacity decision requires 384-dimensional, persisted-startup, memory, concurrency, and representative-filter measurements; candidate depth currently limits fusion ranks but not exhaustive scoring or full sorting.

### Ingestion

1. A scanner emits `upsert(document)` and `delete(document_id)` operations.
2. Format-specific extractors produce normalized UTF-8 plus metadata. Keep PDF, Office, OCR, and web parsing out of the core engine process.
3. A deterministic chunker emits stable chunk ids. Content hashes make unchanged chunks cheap to skip.
4. An embedding worker batches chunks through a chosen model and returns versioned vectors. It can be a local process or network service.
5. The Zig writer appends operations to a write-ahead log, builds immutable lexical and vector segments, then atomically publishes a new manifest.

### Lexical segment

- sorted term dictionary;
- compressed postings with document-id gaps and term frequencies;
- per-chunk length plus corpus statistics for BM25;
- skip blocks for faster conjunction and top-k traversal;
- stored fields for citations and result snippets.

Start with varint-coded postings and simple block maxima. Consider an FST term dictionary and SIMD codecs only after profiling.

### Vector segment

- versioned dense vectors associated with the same chunk ids;
- exhaustive scan first, with contiguous aligned storage;
- HNSW when measurements show scan latency or memory bandwidth is the limiting factor;
- optional scalar/product quantization only after recall and memory budgets are explicit.

Embedding inference is intentionally outside the first Zig engine. Zig owns vector storage, distance calculation, filtering, and approximate-nearest-neighbor traversal. A model runtime can later be linked through C ABI or called as a service without coupling index formats to one model.

### Query path

```text
query
  +-> tokenizer -> lexical top N ----+
  +-> embedder  -> semantic top N ---+-> RRF -> optional reranker -> top K evidence
  +-> filters -----------------------+
```

Retrieve each channel independently, fuse by rank, and preserve component ranks in the response. RRF is the first production default because BM25 and cosine scores are not calibrated to each other. A cross-encoder or LLM reranker can later reorder a small candidate set, but must not erase provenance.

### Reliability

- immutable segments and checksummed manifests;
- crash recovery by replaying the write-ahead log after the last committed sequence;
- background compaction with snapshot-safe readers;
- bounded queues and admission control rather than unbounded memory growth;
- metrics for ingest lag, p50/p95/p99 latency, candidate counts, fusion overlap, cache hit rate, and index size;
- structured query traces that can explain why a result ranked.

## Option C: distributed search platform

Only take this step when corpus size, throughput, or availability requires it.

| Layer | Responsibility |
|---|---|
| Control plane | collections, schemas, placement, index/embedding versions |
| Ingest log | ordered durable mutations and replay |
| Shards | own lexical and vector segments for a document-id range |
| Replicas | availability and read scaling |
| Coordinator | fan-out, per-shard top N, global fusion/top K, timeouts |
| Object storage | segment snapshots and recovery |
| Evaluation service | judged queries, regression gates, online telemetry |

Prefer document-id hashing for balanced general search; use tenant-first partitioning when isolation is more important than global balance. Filters must be applied consistently in both lexical and vector retrieval, not after top-k selection.

## Shared data contracts

The logical entities should remain stable across all options:

- **Document**: id, source URI/path, content hash, metadata, authorization labels.
- **Chunk**: stable id, document id, text, byte/line span, chunker version.
- **Embedding**: chunk id, model id, dimensions, normalization, vector.
- **Search request**: query text, top k, filters/path scope, index snapshot, optional debug detail.
- **Search result**: chunk id, citation, content, fused score, component scores/ranks.

Never store a vector without its model/version metadata. Re-embedding is an index migration, not an in-place reinterpretation.

## LLM, skill, tool, and agent interface

The first four operations below are the original design; the engine has twelve ("As built" above). Expose narrow operations instead of raw filesystem access:

1. `search_knowledge(query, top_k, path_prefix, filters)` returns cited passages.
2. `read_chunk(chunk_id)` returns the authoritative stored passage and metadata.
3. `list_sources(path_prefix)` helps navigation without dumping content.
4. `index_status()` exposes freshness, versions, and failures.

An agent loop can search, inspect a result, narrow its question, and then answer. The answer policy in the tool response tells the model to cite evidence and acknowledge gaps. Authorization belongs in retrieval so forbidden chunks never enter the prompt.

## Relevance evaluation

Do not select architecture by anecdote. Build a small judged query set containing:

- exact identifier/name lookups;
- paraphrases and vocabulary mismatch;
- mixed lexical/semantic questions;
- negative or unanswerable questions;
- authorization and path-scope cases;
- fresh updates and deletions.

Track recall@k, nDCG@k, mean reciprocal rank, answer citation correctness, unanswerable precision, p95 latency, index size, and ingest freshness. Compare lexical-only, semantic-only, fusion, and reranked fusion on the same judgments.
