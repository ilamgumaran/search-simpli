# Experiment ledger

This file is append-oriented. Record the hypothesis, setup, exact command, observation, conclusion, and next action. Do not rewrite unsuccessful attempts out of history.

## 2026-07-11 — E001: establish the local behavioral reference

**Hypothesis:** A dependency-free implementation can validate the files → chunks → hybrid ranks → cited evidence contract before a durable engine exists.

**Setup:** Two small Markdown fixtures. Python 3.11.1. Line-window chunks, BM25, deterministic hash vectors, RRF with `k=60`, JSON persistence.

**Commands:**

```sh
python3 -m unittest discover -s tests -v
python3 search.py index fixtures/knowledge --out .search/index.json --vector-mode hash
python3 search.py query .search/index.json "How should hybrid search combine results?" --top-k 2
```

**Worked:**

- Three tests passed: Unicode/case tokenization, lexical result/citation, and context/path filtering.
- Two files produced two chunks with no skipped files.
- The hybrid-search fixture ranked first for the fusion question.
- Human-readable and structured context responses share the same retrieval function.

**Did not prove:**

- Hash vectors do not measure semantic understanding.
- The fixture corpus is too small for meaningful relevance or performance claims.
- JSON full rebuilds do not validate incremental indexing or crash recovery.

**Conclusion:** The contract is usable as a reference. The next relevance experiment requires real embeddings and judged questions.

## 2026-07-11 — E002: compile the Zig scoring seed on stable Zig

**Hypothesis:** The initial scoring seed can be pinned to and tested with the current stable Zig release.

**Setup:** No global Zig installation was present. The official Zig download page listed 0.16.0 as the stable release. The macOS ARM64 archive was unpacked at `/tmp/zig-aarch64-macos-0.16.0`.

**Download:**

```sh
curl -L https://ziglang.org/download/0.16.0/zig-aarch64-macos-0.16.0.tar.xz -o /tmp/zig-aarch64-macos-0.16.0.tar.xz
tar -xJf /tmp/zig-aarch64-macos-0.16.0.tar.xz -C /tmp
```

Source: <https://ziglang.org/download/>

**Attempt 1 — did not work:**

```sh
/tmp/zig-aarch64-macos-0.16.0/zig build test
```

Zig could not open its default global cache at `<home>/.cache/zig` because the workspace sandbox denied that write.

**Adjustment:** Use explicit writable cache paths under `/tmp`.

**Attempt 2 — did not work:** The 0.14-era `build.zig` supplied `root_source_file` directly to `addExecutable`. Zig 0.16.0 requires a `root_module` created with `b.createModule`. The CLI also used removed process-argument and older print APIs.

**Changes:**

- created executable/test modules and passed them as `root_module`;
- changed the entry point to accept `std.process.Init.Minimal` and iterate `init.args`;
- supplied the formatting tuple to `std.debug.print`.

**Final validation — worked:**

```sh
cd zig
/tmp/zig-aarch64-macos-0.16.0/zig build \
  --global-cache-dir /tmp/zig-global-cache \
  --cache-dir /tmp/search-zig-test-cache test
/tmp/zig-aarch64-macos-0.16.0/zig build \
  --global-cache-dir /tmp/zig-global-cache \
  --cache-dir /tmp/search-zig-run-cache run -- --help
```

- All three scoring tests passed with exit code 0.
- The `searchd --help` seed compiled and ran with exit code 0.

**Conclusion:** Pin Zig 0.16.0 for the next phase. Toolchain/API drift is real and should remain visible in the project state. The current Zig code validates ranking primitives only; it is not yet an index.

## 2026-07-11 — E003: allocation-free Zig hybrid retrieval core

**Hypothesis:** Before persistent segments exist, Zig can provide a testable ground-up retrieval core whose result semantics match the architecture: independent lexical and semantic scores/ranks, bounded candidate lists, RRF, deterministic top-k, and explanations.

**Setup:** Zig 0.16.0. Caller-owned document/result slices. ASCII token analysis, corpus-level BM25 scans, exact cosine scan over supplied vectors, rank assignment, per-channel candidate cutoff, and RRF.

**Command:**

```sh
cd zig
/tmp/zig-aarch64-macos-0.16.0/zig build \
  --global-cache-dir /tmp/zig-global-cache \
  --cache-dir /tmp/search-zig-final2-cache test --summary all
/tmp/zig-aarch64-macos-0.16.0/zig build \
  --global-cache-dir /tmp/zig-global-cache \
  --cache-dir /tmp/search-zig-demo2-cache run -- demo
```

**Worked:**

- Thirteen Zig tests cover analysis, BM25, cosine, lexical-only retrieval, semantic-only retrieval, overlap fusion, candidate depth, empty evidence, and invalid workspace/vector dimensions.
- The demo returned `hybrid-guide` first because it was rank 2 in both channels; the single-channel rank-1 documents followed it.
- All result storage is caller-owned, making allocation and capacity explicit.
- Result explanations preserve raw component scores, component ranks, and fused score.

**Initial behavior adjusted:** The first demo gave every positive cosine score a fusion contribution. Even a weak semantic rank could therefore help a primarily lexical result. Real hybrid retrieval should fuse bounded candidate sets, so `candidate_k` is now applied independently after each channel ranks and before RRF.

**Did not prove:**

- Manually supplied vectors do not validate semantic relevance.
- ASCII tokenization is not sufficient for multilingual or fully general source/document search.
- Corpus statistics and rank assignment are scan-based and quadratic; this is a correctness baseline, not a scalable index.
- No files, manifests, checksums, postings, updates, or recovery paths are implemented in Zig yet.

**Conclusion:** The in-memory Zig behavior is now concrete enough to serve as the query oracle for persistent postings/vector segments. Real embeddings and a judged corpus remain the relevance priority; binary segment work is the next independent engine priority.

## 2026-07-11 — E004: immutable Zig segment and ranking round trip

**Hypothesis:** A minimal binary format can preserve stored documents and vectors, detect corruption, use caller-owned decode storage, and reproduce hybrid query results before postings or filesystem publication exist.

**Format:** 36-byte little-endian versioned header, document records containing id/text/vector, and FNV-1a checksum over header metadata plus payload. The byte layout is specified in `docs/segment-format-v1.md`.

**Worked:**

- Encode calculates exact capacity and rejects undersized buffers or inconsistent vector dimensions.
- Inspect rejects bad sizes and checksum changes in both header metadata and payload.
- Decode borrows id/text bytes without copying and writes aligned vectors into caller-owned `f32` storage.
- A golden test runs the same query before encoding and after decoding, then compares result ids, component ranks, and fused scores.
- The full Zig suite now contains nineteen passing tests.

**Design correction:** The initial checksum covered only payload bytes. That left document count and vector-dimension metadata outside the checksum. The implementation now hashes header bytes 0–27 followed by the payload, excluding only the checksum field itself.

**Did not prove:**

- The codec is not published atomically to a filesystem and has no manifest or recovery behavior.
- It stores text and dense vectors without compression.
- FNV-1a detects accidental changes but does not provide cryptographic authenticity.
- It is not an inverted lexical index; BM25 still scans stored text.

**Conclusion:** The engine now has a tested persistence boundary and a correctness oracle. The next storage milestone is a term dictionary plus postings section; the next relevance milestone remains real embeddings over a judged corpus.

## Unrun experiments

- E005B: modern neural embedding provider versus BM25 and PPMI on 50–100 judged queries.
- E006: fixed line windows versus heading/structure-aware chunks.
- E007: Python golden results versus Zig postings/vector implementation.
- E008: exact vector scan capacity and latency breakpoint.

## 2026-07-11 — E004B: inverted postings versus the scan oracle

**Hypothesis:** An inverted term dictionary and postings can avoid scanning non-matching text while preserving the scan oracle’s BM25 and hybrid result semantics.

**Implementation:** Two-pass, caller-owned build. Each term records document frequency and a contiguous posting range. Each posting records document index and term frequency. The index retains document lengths and average length. Query terms traverse matching posting ranges and produce a lexical score array consumed by the shared hybrid fusion function.

**Worked:**

- Repeated terms produce one per-document posting with the correct term frequency.
- Postings BM25 matches scan BM25 within `0.000001` for every document in the golden corpus.
- Postings-driven hybrid results match scan-driven ids, component ranks, and fused scores.
- An integrated segment → decode → postings build → query test preserves the original in-memory result ordering.
- The Zig suite now contains twenty-four passing tests.

**Did not prove:**

- The first-seen dictionary uses linear lookup and the builder uses repeated token scans; build complexity is not production-ready.
- Postings are not yet serialized, compressed, skipped, or block-max annotated.
- Query score collection still allocates no heap but requires a dense caller-owned score per document.
- Unicode analysis and phrase positions remain undecided.

**Conclusion:** The lexical engine now has an actual inverted retrieval path and a scan oracle guarding correctness. Persisting dictionary/postings sections is the next engine storage step.

## 2026-07-11 — E004C: local knowledge tools for an LLM or agent

**Hypothesis:** The reference index can support skill/tool/agent behavior through narrow retrieval operations without exposing unrestricted filesystem access or coupling to one LLM provider.

**Implementation:** Newline-delimited JSON-RPC 2.0 over standard input/output with `search_knowledge`, `read_chunk`, `list_sources`, and `index_status`.

**Worked:**

- Search returns the existing cited evidence envelope and supports pre-ranking path scope.
- A returned chunk id can be read authoritatively without accepting a file path from the model.
- Source listing reveals navigation metadata without dumping file content.
- Status reports snapshot freshness, vector mode, counts, and skipped inputs.
- Structured validation rejects missing chunks, unknown methods such as `read_file`, bad `top_k`, and unknown parameters.
- The process emits a parse error for malformed JSON and continues serving the next request.
- Seven Python tests pass, and a live piped two-request session returned search evidence followed by status.

**Did not prove:**

- No actual LLM provider is connected, so answer generation and citation faithfulness are not evaluated.
- JSON-lines is not yet an MCP or network service transport.
- Path prefix is a scope mechanism, not authenticated per-user authorization.
- Index updates require rebuilding and restarting the process.

**Conclusion:** The “LLM on top” boundary is now runnable and model-independent. Connecting a chosen model becomes an adapter/evaluation task rather than a search-engine redesign.

## 2026-07-11 — E004D: judged retrieval modes expose fake-vector regression

**Hypothesis:** Running lexical, vector, and hybrid modes against the same explicit judgments will expose whether a vector channel actually improves relevance.

**Setup:** Two fixture queries, path-level relevance judgments, `k=1`, macro recall, success rate, and mean reciprocal rank. Compared an index without vectors to an explicitly generated deterministic hash-vector index.

**Observed:**

| Run | Recall@1 | Success@1 | MRR |
|---|---:|---:|---:|
| no vectors / lexical | 1.0 | 1.0 | 1.0 |
| no vectors / hybrid | 1.0 | 1.0 | 1.0 |
| hash / vector | 0.5 | 0.5 | 0.5 |
| hash / hybrid | 0.5 | 0.5 | 0.5 |

**What did not work:** The hash channel ranked the LLM-contract chunk over the relevant hybrid-search chunk for the fusion question. RRF then promoted the wrong vector-supported result above the correct lexical result. Dense vectors alone did not add meaning.

**Decision:** Index creation now defaults to `vector_mode=none`. Hash mode requires an explicit flag and evaluation reports warn that it measures mechanics, not semantics. Hybrid mode safely reduces to lexical when no vector channel exists.

**Worked:** The evaluator reports aggregate and per-query results, validates judgment suites, and made a relevance regression visible enough to change the default. Eleven Python tests pass.

**Did not prove:** Two queries cannot select a real embedding model or fusion configuration. E005 still requires a representative corpus, substantially more judgments, and a real versioned embedding provider.

## 2026-07-11 — E005A: ground-up distributional semantics

**Hypothesis:** A corpus-trained word co-occurrence model with PPMI weighting can retrieve related vocabulary without exact token overlap, providing a real ground-up semantic baseline without external dependencies.

**Setup:** Five synthetic files. Training files use “car” and “doctor”; scoped target files use “automobile” and “physician” in deliberately parallel contexts. Query retrieval is restricted to `target/`, where the exact query words do not occur. Two judged queries at `k=1`.

**Observed:**

| Mode | Recall@1 | Success@1 | MRR |
|---|---:|---:|---:|
| lexical | 0.0 | 0.0 | 0.0 |
| co-occurrence vector | 1.0 | 1.0 | 1.0 |
| hybrid | 1.0 | 1.0 | 1.0 |

**Worked:** The model learned context similarity, retrieved both vocabulary-mismatched targets at rank 1, requires no network/model dependency, and stores its id/dimensions/window/vocabulary cap with the index.

**Did not prove:** The corpus was designed to make the distributional relationship learnable. This result does not establish quality on real documents, unknown terms, polysemy, negation, or broader language. Dense model storage is capped but quadratic. It is not a neural embedding benchmark.

**Conclusion:** Ground-up semantic retrieval is now functional and distinguishable from the failed hash projection. E005B remains: compare it, BM25, fusion, and a modern versioned neural embedding model on a representative judged corpus.

## 2026-07-11 — E005C: persistent lexical section and Zig test-harness audit

**Hypothesis:** A separate immutable lexical byte section can restore dictionary/postings state after restart and preserve BM25/hybrid behavior without tokenizing stored text again.

**Implementation:** `HYBLEX01` with a 64-byte versioned header, document-length section, variable term dictionary, fixed-width postings, caller-owned aligned decode arrays, and FNV-1a over header metadata plus payload.

**Worked:**

- Persisted postings reproduce in-memory BM25 scores within `0.000001`.
- Persisted lexical scores preserve final hybrid ids, lexical ranks, semantic ranks, and fused scores.
- Header and payload changes are detected, caller capacities are explicit, and inconsistent posting metadata is rejected.
- The byte layout and validation order are specified in `docs/lexical-segment-format-v1.md`.

**Validation failure discovered:** A direct filtered Zig run returned `All 0 tests passed`. Zig lazily analyzed the root module exports, so the prior build step compiled modules but did not prove that every imported module’s test blocks executed. Earlier ledger statements describing 13, 19, or 24 “passing Zig tests” were based on declared test counts plus a successful build and were too strong.

**Correction:** `root.zig` now contains a test that explicitly references every engine module, forcing their test suites into the runner. The first real full run executed 30 tests: 29 passed and one failed. The failing corruption test expected `ChecksumMismatch` but received `InvalidSectionLength` because count-derived validation happened before header checksum verification. Inspection now verifies declared total size and checksum before trusting derived section lengths.

**Final evidence:** A direct `zig test src/root.zig` and `zig build test --summary all` both report 30/30 executed tests passing.

**Did not prove:** The two persistent sections are not yet bound by an atomic manifest, published through crash-safe filesystem operations, compressed, merged, or incrementally updated.

**Conclusion:** Durable exact lexical state now exists and the Zig validation evidence is trustworthy. The next storage milestone is an atomic generation manifest and publication/recovery protocol.

## 2026-07-11 — E005D: atomic generation selection and restart query

**Hypothesis:** Generation-unique immutable section files plus one atomically replaced manifest can ensure readers observe either the old complete snapshot or the new complete snapshot, never a half-published combination.

**Implementation:** `HYBMAN01` records generation, analyzer/model ids, safe section filenames, byte lengths, internal checksums, and shared counts. `publication.zig` validates all bytes, writes and syncs non-replacing immutable files, then syncs and atomically replaces `MANIFEST`. `loadCurrent` reads only that selected generation and validates it again.

**Worked:**

- Generation 1 publishes to a temporary filesystem directory and loads successfully.
- Loaded document/vector and lexical bytes decode, score, fuse, and return the expected hybrid top result.
- Generation 2 replaces manifest selection and is observed by the next load.
- Reusing generation-1 immutable filenames fails with `PathAlreadyExists`; generation 1 remains current.
- A corrupted document section is rejected before `MANIFEST` becomes visible.
- Manifest metadata/payload corruption and cross-section count disagreement are separately rejected.
- The fully loaded Zig suite now executes 38/38 tests successfully.

**Did not prove:** Portable directory sync is unavailable through the current Zig API used here, so file sync plus atomic name replacement establishes process-level atomicity but not every power-loss durability guarantee. Writer locking, reader-safe garbage collection, crash-orphan scanning, and incremental updates remain.

**Conclusion:** A restartable, coherent, atomically selected Zig search snapshot now exists. The next durability work is writer serialization, platform-specific directory sync, and generation lifecycle management—not another index-format redesign.

## 2026-07-11 — E005E: writer lease and conservative recovery scan

**Hypothesis:** One advisory writer lease can serialize local publication, while a non-destructive directory scan can identify current and unreferenced generation files without racing active readers.

**Worked:**

- A second writer handle cannot acquire `WRITER.LOCK` while the first exclusive lease is held.
- Releasing the first lease allows the next writer to acquire it.
- `publishSerialized` holds the lease around the complete immutable-files-plus-manifest transaction.
- With a valid current manifest, scanning reports its two referenced files, one orphan document file, one orphan lexical file, and one unrelated file.
- Without a manifest, recognized generation files are reported as orphans.
- The full engine suite now executes 41/41 tests successfully.

**Deliberate non-action:** The scanner does not delete orphans. A file unreferenced by the newest manifest may still be held by a reader using an older immutable snapshot. Destructive cleanup requires a reader lease, epoch, reference-count, or conservative retention policy.

**Did not prove:** Advisory locks only coordinate compliant writers. Distributed writer failover, compare-and-publish generation allocation, invalid-manifest rollback, directory sync, and safe deletion remain.

**Conclusion:** Local publication is serialized and recovery state is observable. The next engine boundary is a loaded snapshot/query API with citation-bearing results, then a service adapter.

## 2026-07-11 — E005F: citation-bearing persisted engine query

**Hypothesis:** A restart-loaded Zig engine can produce the same evidence unit required by an LLM tool—content plus source path/line citation and component ranking explanation—without reading source files at query time.

**Changes:** `hybrid.Document` and `Result` gained path/start/end fields. The `HYBSEG01` writer now emits format version 2 with citation metadata; the reader accepts both versions 1 and 2. `Engine.open` decodes one validated published snapshot, and `Engine.query/evidence` scores persisted postings/vectors and joins results to stored content.

**Worked:**

- V2 citation metadata round-trips and inconsistent partial citations are rejected.
- A manually constructed v1 record loads through the v2 reader with empty citation fields.
- Hybrid results preserve citation fields before persistence.
- A filesystem-published snapshot opens into `Engine`, executes BM25 + exact cosine + RRF, and returns the expected passage with chunk id, `guides/hybrid.md:1-6`, content, and both component ranks.
- The full suite executes 45/45 Zig tests successfully.

**Did not prove:** There is no Zig JSON/MCP/HTTP adapter yet, query embeddings are still supplied by the caller, authorization filters are absent, and v1 snapshots require reindexing to gain citations.

**Conclusion:** The durable Zig core now reaches cited evidence. The next product boundary is a local service/tool adapter plus a real query-embedding provider.

## 2026-07-11 — E005G: live persisted Zig JSON-RPC tool process

**Hypothesis:** The persisted Zig engine can expose the same narrow search/read/list/status contract as the Python reference and serve real newline-delimited JSON-RPC requests without granting filesystem authority.

**Worked:**

- `Service` implements scoped lexical/vector/hybrid search, authoritative scoped chunk reads, sorted source listing, and index status.
- Path exclusions and retrieval mode are applied before component ranks.
- `rpc.zig` validates JSON-RPC envelopes, known fields, top-k, candidate depth, retrieval mode, query-vector dimensions/values, and scoped reads.
- `searchd init-demo` publishes a real generation through the writer/manifest path.
- `searchd serve` loads that generation, allocates workspaces from manifest counts, and processes stdin/stdout JSON lines.
- A live process received four requests and returned valid status, lexical-search, hybrid-search, and cited read responses.
- The full suite executes 51/51 Zig tests and 13/13 Python tests successfully.

**Observed ranking nuance:** With three semantic candidates admitted, a weak rank-3 contribution narrowly promoted the lexical guide in the hybrid request. Candidate depth is now an explicit RPC parameter; `candidate_k: 2` removes that tail contribution and returns the passage supported near the top of both channels.

**Follow-up evidence:** A second live process request with `candidate_k: 2` returned `hybrid-guide` at `guides/hybrid.md:1-6`, with both lexical and vector rank equal to 2. Python core, CLI, and tool-server candidate depth were then aligned with the same `candidate_k >= top_k` rule.

**Security correction:** Python `read_chunk` now accepts the same optional path prefix. An id learned under one scope cannot be reused under another; out-of-scope and unknown ids share the same error.

**Did not prove:** Query vectors still come from the caller, not a real neural provider. The loop is single-threaded, path prefixes are not authenticated authorization, and there is no MCP/HTTP framing, deadlines, metrics, or direct LLM generation.

**Conclusion:** Both simple Python and durable Zig implementations now provide a runnable LLM-tool retrieval surface. The next relevance/product risk is real embedding inference and representative authorization-aware evaluation.

## 2026-07-11 — E005H: Python files-to-Zig persisted semantic bridge

**Hypothesis:** A language-neutral snapshot contract can carry cited chunks and a ground-up semantic model from the simple Python file indexer into the durable Zig engine, while query vectors from the exact same model preserve meaning-based retrieval.

**Setup:** The Python semantic fixture was indexed with `cooccurrence-ppmi-v1`. `export_zig.py` emitted interchange format v1 with generation, analyzer/model identity, cited documents, and vectors. Zig `import-json` validated the complete payload, rebuilt ASCII lexical postings, encoded both immutable sections and their manifest, and published generation 1.

**Worked:**

- Python exported 5 documents with 34-dimensional PPMI vectors.
- Zig imported them as 34 lexical terms and 68 postings, then reopened the generation through the ordinary persisted engine path.
- `index_status` reported generation 1, analyzer `ascii-alnum-v1`, model `cooccurrence-ppmi-v1`, 34 vector dimensions, and 5 documents.
- `embed_query.py` reconstructed the exact index model and embedded `car`.
- A scoped Zig vector request returned `target/automobile.md:1-2` at vector rank 1. This is the intended vocabulary-mismatch case: the query says `car` and the evidence says `automobile`.
- Import validation rejects unsupported format/analyzer metadata, inconsistent dimensions, and malformed document/vector data.
- The full validation suites execute 18/18 Python tests and 53/53 Zig tests.

**Did not work:** A hand-copied vector request returned JSON-RPC `Invalid params` because the manually assembled array did not preserve the model's required shape. Directly piping a machine-generated vector from `embed_query.py` succeeded. Model vectors must travel as checked data, not presentation text.

**Did not prove:** The five-document fixture does not establish real-world quality, throughput, memory use, or neural embedding value. JSON import currently materializes the full payload. The caller still orchestrates query embedding, and model-id routing, authorization, Unicode parity, incremental updates, and direct answer generation remain outside the bridge.

**Conclusion:** Files-to-durable-Zig search is now a working vertical slice rather than an architectural placeholder. The next semantic step is not another persistence format: automate the query-model gateway and run E005B on a representative judged corpus with a versioned modern provider.

## 2026-07-11 — E005I: text-only, fail-closed query-embedding gateway

**Hypothesis:** An LLM-facing process can accept ordinary text search parameters, select the exact model used by the persisted Zig snapshot, and inject compatible query vectors without exposing vector mechanics or weakening lexical search.

**Correctness issue discovered:** `cooccurrence-ppmi-v1` named an algorithm family, not one trained artifact. Two folders can produce incompatible vocabularies and weights under the same family name, and dimensions alone do not prove compatibility.

**Implementation:** PPMI training now hashes a canonical representation of its family, window, dimensions, vocabulary, and learned word vectors. The full fingerprint becomes the model id exported into `HYBMAN01`; the shorter family remains descriptive metadata. `zig_gateway.py` reads Zig `index_status` at startup, compares the full id and dimensions, embeds vector/hybrid queries, forwards lexical/read/list/status unchanged, and rejects caller-supplied vectors.

**Worked:**

- Identical trained artifacts produce the same fingerprint; different corpora produce different fingerprints.
- Legacy family-only Python indexes derive an exact fingerprint when loaded.
- The live snapshot reported generation 2, 5 documents, 34 dimensions, and model `cooccurrence-ppmi-v1-sha256-78fa...2931`.
- A text-only vector query `car` returned `target/automobile.md:1-2` at vector rank 1.
- A text-only hybrid query `doctor` returned `target/physician.md:1-2` at vector rank 1.
- A text-only lexical query `automobile` returned the exact passage at lexical rank 1 without embedding.
- Pairing the snapshot with a different folder model was rejected before serving; the gateway exited 2 and reported both incompatible identities/dimensions.
- The Python suite now executes 25/25 tests; the existing Zig engine suite remains 53/53.

**Did not work:** The first live import command was invoked from the repository root rather than `zig/`, so Zig could not find `build.zig` and no manifest was published. The gateway then failed startup when the backend could not load `MANIFEST`. Re-running import from `zig/` succeeded. This is an invocation error, but it also demonstrated that the gateway does not silently serve an absent snapshot.

**Did not prove:** PPMI remains a controlled baseline. The gateway is synchronous, starts a `zig build run` child, and has no deadlines, concurrency pool, authentication, metrics, neural provider, or secret/egress policy. Exact model compatibility prevents invalid vector comparisons; it does not establish relevance quality.

**Conclusion:** Agents can now use the durable Zig engine through a text-only, cited search contract with automatic semantic embedding and a fail-closed model handshake. E005B—the representative judged comparison with a pinned modern model—is now the highest-value relevance experiment.

## 2026-07-11 — E005J: optional local neural provider and 20-query diagnostic

**Hypothesis:** A pinned pretrained model will improve paraphrase retrieval beyond both BM25 and corpus-only PPMI while preserving the model-independent Zig storage/query boundary.

**Selection:** The optional environment installed `fastembed==0.8.0` and downloaded `BAAI/bge-small-en-v1.5` into `/tmp`. The provider uses local ONNX inference, separate passage/query calls, 384 dimensions, batch operations, and L2 normalization. Fixed query/passage probes produce an exact runtime/model conformance id stored through Python, interchange, and Zig.

**Worked:**

- The base Python environment remains dependency-free; neural imports are lazy and emit a concise provider error when unavailable.
- A provider-neutral interface now covers metadata, document batches, and query batches; a language-neutral schema records the future process form.
- The two-query controlled suite scored 0.0 lexical and 1.0 neural vector/hybrid at k=1.
- On 20 mixed-domain diagnostic queries, success@1 was BM25 0.60, PPMI vector 0.70, neural vector 0.90, and neural equal-RRF 0.85.
- At k=3, neural vector and neural hybrid both reached 1.0 success; MRR was 0.95 vector versus 0.925 hybrid.
- Python exported the neural index, Zig imported generation 3 with 384 dimensions, and the gateway returned `target/automobile.md:1-2` for `car` (cosine 0.7797) and `target/physician.md:1-2` for `doctor` (cosine 0.7293).
- Provider contract tests cover normalized document vectors, distinct query vectors, identity mismatch, missing provider, lexical operation without the optional runtime, gateway injection, and structured runtime failures. The full Python suite now executes 30/30 tests.

**Fusion finding:** Equal RRF regressed neural success@1 from 0.90 to 0.85. Two losses were symmetric rank swaps: lexical rank 1/vector rank 2 tied lexical rank 2/vector rank 1. Stable chunk-id ordering then decided relevance. Fusion needs held-out weight/routing/reranking experiments; it is not automatically superior.

**Did not work:** The first package installation and model download attempts failed under restricted network access, then succeeded with explicitly approved temporary downloads. A later evaluation used the empty default model cache instead of `/tmp/search-fastembed-models`, attempted offline model discovery, and failed; passing the recorded cache path succeeded.

**Did not prove:** The 13-document/20-query corpus is authored diagnostic data, not representative user behavior. It has no graded judgments, held-out tuning split, independent assessors, latency/throughput measurements, multilingual data, or artifact supply-chain policy. The provider process is not pooled and authorization/incremental re-embedding remain absent.

**Conclusion:** A real pretrained semantic model now completes the files → Python provider → Zig persisted hybrid engine → text-only agent tool path and materially improves diagnostic top-1 relevance. The next relevance claim must come from 50–100 real user-derived questions with a held-out evaluation split; the next engine safety step is authorization filtering before both channels rank candidates.

## 2026-07-11 — E005K: persisted pre-retrieval authorization

**Hypothesis:** One canonical document-label policy can prevent forbidden chunks from entering lexical ranks, vector ranks, fusion, source discovery, and authoritative reads across both the Python reference and persisted Zig engine.

**Policy:** `all-required-labels-v1`. All matching path rules union their labels; principals must possess every required label. Public documents have none. Principal labels are gateway configuration, not LLM-controlled parameters.

**Worked:**

- Python validates safe path rules and canonical labels, stores them on every chunk, filters before lexical/vector scoring, and reuses the same principal for list/read.
- Interchange v1 now carries required-label arrays. Zig import bounds, validates, sorts, deduplicates, and packs them.
- `HYBSEG01` v3 persists a canonical newline-separated required-label field and decodes it zero-copy. V1/v2 remain readable as unlabeled/public.
- Zig filters unauthorized documents before component ranks and fusion. Service list/read recheck the same requirements.
- Raw RPC accepts at most 64 validated internal labels using stack storage. The gateway rejects caller-supplied labels and injects its configured principal into search/list/read.
- Python executes 35/35 tests and Zig executes 56/56 tests, including denied and authorized paths in both channels and leak-free RPC parsing.
- A live generation-4 snapshot contained public, tenant, and engineering documents. Anonymous saw one source; tenant saw two; engineering saw three. Confidential and engineering queries/reads followed the same boundaries. A forged principal returned `-32602`.

**Did not work:** The first Zig RPC implementation allocated a label-slice array from the supplied allocator. Functional assertions passed, but the debug allocator reported three leaks in tests. Replacing allocation with a fixed 64-label stack workspace removed the leaks and bounded request complexity.

**Did not prove:** The CLI-configured principal is not authentication. `index_status` still exposes global counts, and BM25 uses corpus-global statistics before unauthorized scores are zeroed, leaving potential aggregate/timing side channels. Static rules require reindexing after ACL changes. V1/v2 records are public by interpretation. Storage encryption, logs, backups, operator access, token verification, and tenant isolation are outside this experiment.

**Conclusion:** Forbidden content now has one enforced path from indexing through retrieval and authoritative reads, rather than relying on prompt instructions or path scopes. A production multi-tenant design must next choose label-aware corpus statistics or separate tenant indexes, and must derive principals from authenticated identity rather than CLI input.

## 2026-07-11 — E005L: content-hash incremental reuse with full Zig publication

**Hypothesis:** The platform can avoid repeated file extraction and neural inference without prematurely introducing query-visible delta segments: reuse unchanged work in Python, then publish one complete immutable Zig generation.

**Contract:** Indexes record root, `line-window-v1` chunk parameters, vector mode/exact model, source path/SHA-256, chunks, vectors, and access labels. Incremental reuse fails closed on root, chunker, vector-mode, neural-id, or dimension mismatch. Indexes created before source-hash metadata require a fresh base build.

**Worked:**

- Unchanged files reuse chunk ids, terms, citations, and stored vectors.
- ACL-only changes relabel reused chunks without invoking document embeddings.
- Neural mode batches only changed/new chunks and makes no provider call for an empty batch.
- Deleted paths disappear. Existing but transiently unreadable files retain prior chunks and are marked stale with the error.
- No-change PPMI reuses the model; any corpus content change retrains and re-embeds every chunk because its learned coordinate system is corpus-global.
- Five focused incremental tests cover change/add/delete, no-change, ACL-only change, provider/root/chunker/hash-metadata mismatch, PPMI behavior, and stale-file retention. The full Python suite executes 40/40 tests.
- A real FastEmbed/BGE run over 13 documents modified one, added one, and deleted one. It reused 11 files/chunks and embedded exactly two chunks.
- The new rollback passage ranked first. `cooking/bread.md` was absent from the index.
- Export and Zig import published generation 5 with 13 documents, 333 terms, 460 postings, and 384 dimensions. The gateway returned `storage/rollback.md:1-1` first with cosine 0.7263; listing `cooking/` returned zero sources.

**Did not work:** The first no-change neural test observed one `embed_documents` call containing an empty batch. Although it produced no vectors, it would still create avoidable hosted/runtime overhead. The builder now skips the document batch when there are no pending chunks. The current CLI still initializes the provider and runs conformance probes before compatibility is known.

**Retrieval observation:** A lexical query asking why bread rises returned unrelated passages after the bread file was deleted because common query words still matched. Direct path inspection and source listing proved deletion. This is a stopword/threshold relevance issue, not stale document retention.

**Did not prove:** Zig still rewrites complete sections; there is no watcher, WAL, delta segment, tombstone file, compaction, reader lease, safe obsolete-generation deletion, crash injection, or realistic throughput/latency/size benchmark. Stale-file retention is fixed policy rather than operator-configurable.

**Conclusion:** The system now has a practical middle tier between naive rebuilds and a full LSM-like engine: incremental preparation saves extraction/model cost while complete immutable publication preserves simple query and recovery semantics. Delta segments should be justified by measured freshness or write-amplification limits, not implemented by default.

## 2026-07-12 — E005M: files/folders build scale and Zig ranking bottleneck

**Hypothesis:** The next scalable mechanism should be selected by separating file preparation, artifact size, postings scoring, exact vector scoring, and fusion/ranking rather than assuming ANN or sharding is the first need.

**Setup:** A reusable Python harness generated 100, 1,000, and 5,000 small Markdown files with one chunk each. It measured no-vector and synthetic 384-dimensional full/unchanged builds plus JSON bytes. The synthetic provider exercises vector validation, normalization, copying, serialization, and reuse, but excludes neural inference. A Zig `ReleaseFast` harness built the real postings index and ran the real engine over equal-score documents, forcing every document into lexical and vector consideration with 32 dimensions, `top_k=10`, and `candidate_k=100`.

**Python observations:**

- At 5,000 files, the no-vector build took 591.6 ms and produced 3.31 MB of JSON.
- The synthetic-384 full build took 4.54 s and produced 10.98 MB; unchanged preparation took 2.02 s, reused all 5,000 chunks, and embedded zero chunks.
- At 1,000 files, unchanged one-shot measurements were slower than full builds in both modes. Reuse still enumerates, reads, and hashes every file and reconstructs the index object, so it is not a constant-time change detector. The run had no repetitions/confidence intervals and does not establish a stable regression.
- The vector JSON was about 3.3 times the no-vector JSON at 5,000 chunks. Binary `f32` values alone account for 7.68 MB of the vector payload.

**Zig baseline:** Nested per-result rank scans were O(n²); final insertion sorting was O(n²) in the worst case. Hybrid p50 rose from 0.487 ms at 500 candidates to 174.6 ms at 8,000.

**What did not work:** Replacing the nested scans and insertion sort with allocation-free heap sorts was asymptotically correct, but stage timing still put 43.0 ms of an 8,000-candidate query in ranking. Postings scoring was only 48.5 microseconds. The theoretically safe replacement had poor practical constants for these result records.

**What worked:** Zig's in-place pattern-defeating quicksort uses the same total order—score descending and document index ascending—so ranks are assigned in one pass without losing deterministic ties. Final hybrid p50 was 0.024 ms at 500, 0.049 ms at 1,000, 0.104 ms at 2,000, 0.208 ms at 4,000, and 0.417 ms at 8,000. The same implementation recorded 0.827 ms at 16,000 and 1.69 ms at 32,000. A focused correctness test preserves channel ties, candidate cutoffs, and final fusion order.

**Limits:** These are local synthetic wall-clock runs, not a calibrated performance study. Equal vectors and 32 dimensions do not represent BGE's 384 dimensions or a real score distribution. The benchmark excludes process startup, persisted section open, resident memory, concurrent load, extraction of large formats, real model inference, and end-to-end LLM latency. `candidate_k` limits fusion depth but does not yet avoid exhaustive vector scoring or full sorts.

**Decision:** Keep exact vector scan and the new deterministic `O(n log n)` ranking for the single-node baseline. Do not add HNSW, WAND, quantization, delta segments, or sharding from this result. First measure 384-dimensional persisted snapshots, memory/startup, concurrency, and a representative corpus. Incremental Python reuse remains the simple middle tier when embedding cost is the problem; watcher/delta machinery requires a measured freshness or write-amplification failure.

**Artifacts:** `benchmark_scale.py`, `zig/src/benchmark.zig`, `docs/scale-benchmark.md`, `benchmarks/python-scale-2026-07-12.json`, and `benchmarks/zig-ranking-scale-2026-07-12.json`.

## 2026-07-12 — E005N: graded relevance smoke gate and WANDS 10k diagnostic

**Hypothesis:** A versioned graded evaluator plus a deterministic public-data
adapter can catch ranking regressions on new product data without claiming that
one synthetic fixture or one sampled score proves general relevance.

**Research and protocol:** WANDS was selected as the first real-label profile
because it publishes 42,994 products, 480 queries, and 233,448 Exact/Partial/
Irrelevant judgments under MIT. nDCG@10 is primary because it incorporates graded
usefulness and early rank; MRR@10, success@10, and macro recall@10 remain visible
diagnostics. Exact maps to grade 2, Partial to 1, and Irrelevant/unjudged to 0.
The sampler orders queries by SHA-256 and accepts a query only when all of its
positive products fit the cap, then fills with judged negatives and stable
distractors.

**Implementation:** Evaluation suite v2 validates integer grades 1–3, rejects
duplicate judgments, computes exponential-gain nDCG, and allows a judged path to
earn gain only once when multiple chunks appear. Binary v1 suites remain
compatible. `relevance_smoke.py` builds/evaluates a corpus, writes a
machine-readable report, binds corpus/suite/model/modes/cutoff into `profile_id`,
and fails explicit floors or same-profile regression tolerances. CI runs a
10-product/4-query dependency-free fixture. `prepare_wands_smoke.py` emits a
manifest, bounded product corpus, and v2 suite without committing WANDS data.
The runner can also `--save-index` once and reuse it with `--index`, validating
the corpus root and exact provider identity before vector/hybrid evaluation.

**Sampling result:** The requested 10,000-product/1,000-query WANDS profile
became 10,000 products and 47 queries with 20,669 positive judgments. WANDS has
only 480 total queries, and the positive union for many queries is large; silently
forcing 1,000 or dropping known positives would make the score misleading. The
manifest records requested and actual counts and marks the sample non-comparable
to full WANDS.

**What did not work:** The first adapter rendered five product fields on separate
lines. Search Simpli's line chunker produced 41,377 chunks from 10,000 products,
and repeated chunks from one product occupied top-10 slots. Lexical nDCG@10 was
0.5562, MRR@10 0.8830, success@10 0.8936, and macro recall@10 0.0468. The run
took 5.85 s to build and 12.19 s to evaluate 47 queries.

**What worked:** A deterministic 1,500-character one-line product summary aligned
the retrieval unit with the judged product unit and produced exactly 10,000
chunks. Lexical nDCG@10 improved to 0.6866, success@10 to 0.9149, and macro
recall@10 to 0.0528; build/evaluation fell to 2.78 s/4.56 s. MRR@10 decreased to
0.8574, showing why no single metric should hide the other diagnostics. Four
queries—`living room ideas`, `large bases`, `promo codes or discounts`, and
`white abstract`—had no known positive in the first ten; several exact-name
queries reached nDCG@10 1.0.

**Did not prove:** The capped query set is biased by the closed-positive rule,
unjudged products are treated as zero, WANDS is one product domain, and the run
has no repeated seeds or confidence interval. The authored CI fixture proves
only mechanics. Offline retrieval does not establish user satisfaction, answer
groundedness, latency under load, or calibrated no-answer behavior.

**Neural scale attempt:** A 10,000-product exact BGE run and then a
2,000-product run were terminated after exceeding an interactive smoke-test
duration without producing a report. The failure was neural index construction,
not the relevance formula. A 500-product/11-query/500-positive profile completed:
index construction took 313.4 seconds and three-mode evaluation took 0.934
seconds. Lexical/vector/hybrid nDCG@10 was 0.4176/0.4550/0.4287; MRR@10 was
0.5909/0.6169/0.5584; success@10 was 0.6364/0.8182/0.7273; macro recall@10 was
0.1745/0.2503/0.2048. BGE vector improved every aggregate over lexical.
Equal-RRF improved nDCG, success, and recall over lexical but lost to vector-only
and regressed MRR below lexical. Neural profiles need persisted-index reuse or a
scheduled evidence tier rather than PR CI.

**Decision:** Keep the tiny gate in CI and use the corrected WANDS lexical profile
as a frozen diagnostic baseline. Do not set a universal nDCG target. Treat the
500-product neural result as evidence that semantic retrieval helps and that
equal-RRF still needs tuning, not as a scale claim. Reuse the now-supported
persisted neural index to run a larger identical profile without rebuilding embeddings,
then run full WANDS and a second/user-derived domain before making a production
relevance claim.

**Artifacts:** `relevance_smoke.py`, `scripts/prepare_wands_smoke.py`,
`fixtures/relevance-smoke/`, `docs/relevance-benchmark.md`, UC-005, and the three
`benchmarks/wands-10k-*.json` and `benchmarks/wands-500-neural-*.json` evidence files.

## 2026-10-13 — Native Linux publication and CI gate (S1-T19)

**Hypothesis:** The current standalone engine should execute its existing native checks on Linux before adding them to CI. Setup used official checksum-verified Zig 0.16.0, then Dart 3.13.2 and NDK r28c, in the existing cloud checkout; library/CLI overrides were unset.

**Observed baseline, main `b722c45`:** 131/173 Zig tests passed, 42 failed; the C ABI harness did not compile (`mkdtemp` undeclared under C11); Python 93 passed, 1 failed, 4 skipped. The four-query relevance smoke passed. A real syscall trace showed an `O_PATH` directory handle followed by `fsync = EBADF`. Section file sync succeeded, isolating a handle incompatibility rather than a filesystem without sync support.

**Change and result, runtime/artifact `90f5767`:** Publication reopens the same directory as a readable descriptor for each barrier and closes it on exit; the C harness requests POSIX declarations. Zig 173/173, C ABI 16/16, Python 94 pass/4 skip, Dart 57/57 plus clean analysis, and relevance smoke all passed. Restoring the old sync call in a scratch copy with fresh Zig caches failed the real-directory regression (132 pass/41 fail overall). Real-process EIO injected at the final directory barrier produced exit 1 and closed the descriptor while keeping a complete, queryable generation. A deliberately wrong toolchain checksum prevented extraction. Packaged libraries were rebuilt and stamped; macOS stayed byte-identical, Android changed, contract 1.2.0 stayed unchanged.

**Limits and decision:** Local Linux tests and syscall probes establish this compatibility fix. A traced full-suite diagnostic was terminated after sufficient syscall evidence (143); the separate untraced full suite passed (0). Three macOS ctypes tests and the Unicode-table check skipped on this Python host. Linux Dart checks used a fresh default-loader library outside Git. macOS/Android device execution and Flutter integration remain separate. Add the pinned native Linux CI gate alongside dependency-free CI; record actual GitHub execution in [S1-T19](docs/tasks/S1-T19.md), and keep delivery as a reviewable branch/PR. These relevance fixtures remain mechanics evidence.


## 2026-10-25 — Directory content search audit and filename gap

**Hypothesis:** The current native Zig/Python index already supplies directory
content search and LLM citations; filename-only recall may be a separate gap.

**Setup:** Main `9c3265a`, pinned Zig 0.16.0, Linux, Python 3.12.14; disposable
invented English/Tamil text files, including an ignored hidden file. No private
folder, network extraction, runtime source change or native-library rebuild.

**Commands (from the repository root, pinned `zig` on PATH):**

```sh
(cd zig && zig build test -j2 --summary all)
(cd zig && zig build test-abi -j2 --summary all)
(cd zig && zig build -j2 --summary all)
python3 -m unittest discover -s tests -v
python3 relevance_smoke.py fixtures/relevance-smoke/corpus fixtures/relevance-smoke/judgments.json --mode lexical --top-k 10 --min-ndcg 1 --min-mrr 1 --min-recall 1 --min-success 1
python3 scripts/diagnose_directory_search.py --searchd zig/zig-out/bin/searchd
```

**Observed:** 176/176 Zig tests, 16/16 C ABI checks, CLI build and 97 Python
passes / 4 skips. Three skipped checks require macOS-arm64 shipped libraries;
one checks a different Python Unicode-table version. The four-query mechanics
smoke passes all four aggregate metrics at 1.0. Both directory paths return
actual English/Tamil body passages, hide ignored content and remove/update/rename
sources on explicit refresh. English and Tamil filename-only queries return zero.
The reversed quoted query matches a body where that exact phrase is absent.

**Limits and decision:** This is current-behavior evidence, not filename-search
implementation, exact-phrase support, representative relevance or a scale/device
benchmark. Correct the documentation. Extend the existing inverted index with
CAP-16's proposed separate filename field rather than introducing another base
search engine. Publish diagnostic evidence and DS tasks; require exact format
review and named maintainer approval before runtime build. Existing recovery
PR #11 still requires its equipped-Mac integration and is not merged here.

**Artifacts:** [Directory task/evidence record](docs/tasks/directory-search.md),
[CAP-16](docs/requirements/cap-16-directory-filename-search.md), and
`scripts/diagnose_directory_search.py`, and the [compact recorded observations](benchmarks/directory-search-current-2026-10-25.json).

## 2026-10-31 — S3-T6: the MCP server (CAP-13 realized by CAP-19 FR-24)

**Hypothesis:** The read tools can be served over MCP (stdio) with results
semantically equal to the JSON-RPC server's, no new powers (the principal
from the command line, no caller vectors, writes behind a flag), and an
adapter overhead far under CAP-13's 5 ms p95 gate.

**Setup:** `searchd mcp` (`zig/src/mcp.zig`), MCP revision `2025-11-25`,
every result from `zig/src/ops.zig` (the RPC server's producer). The
family-folder fixture as three host roots plus a labelled root. MacBook Pro,
Apple M5 Pro (18 cores), 48 GB, macOS 26.6.2 (25G83), Zig 0.16.0, Python
3 standard library only.

**Commands:**

```sh
python3 -m unittest tests.test_mcp -v
python3 tests/mcp_client.py <searchd> <index-dir>
python3 scripts/mcp_overhead.py --optimize ReleaseSmall
python3 scripts/mcp_overhead.py --optimize ReleaseFast
```

**Observed:** the conformance sequence passes (27 checks); `structuredContent`
equals the RPC `result` for 66 judgment-derived requests and for one request
per tool with no optional field (100%), and refusals carry the RPC error
object; forged `principal_labels`/`query_vector` are refused; hidden and
absent files answer alike for tools and resources. Overhead over the direct
`ops` call, paired per request, p95 per repetition (ReleaseSmall): `find`
25.0 / 28.9 / 25.2 µs, `search_knowledge` 42.4 / 44.9 / 43.5 µs; start-up to
the `initialize` response p50 21.0 ms (most of it opening the index).

**Limits:** the overhead is measured from a Python client (an upper bound:
its own JSON and pipe work is included); one client per process; a real
agent over a judged snapshot (CAP-13 *Validated*) is not done here.

**Conclusion:** CAP-13 is Diagnostic; I-01 done. Details: [S3-T6](docs/tasks/S3-T6.md),
[MCP server](docs/mcp-server.md).

## 2026-11-01 — Recovery and filename/S3 integration

Hypothesis: integrating the filename field with S3 requires a distinct manifest
version and body-ordinal authorization, while exact committed mutation state
removes crash-reconstruction ambiguity. Implemented v3 and embedded state,
restricted writes and handle-relative no-follow reads. Added real-process
integration and directory-replacement regressions. Intermediate failures,
verification, native packaging and limits are recorded in
[the task report](docs/tasks/recovery-filename-integration.md). No production
relevance or device-execution claim is made.

## Filename query access/scratch regression guard

S4-T2's restored quadratic anchor scan could pass 295 tests. New 1k/10k
protected-body tests reject actual body-record reads during filename scoring;
a restored scan in a scratch copy fails at its first guarded read. A linear
fixed-buffer envelope also covers filename/both scratch with label/root/path
scopes. The test exposed and removed a redundant comparator self-read. This
is algorithm-regression evidence, not relevance or device evidence. Results,
limits, negative controls and genuine package provenance: [task report](docs/tasks/filename-complexity-guard.md).

## 2026-10-19 — Occupied generation symlink recovery (S1-T23, from PR #11)

**Hypothesis:** Slot occupancy must describe the directory entry, not whether a symlink target can be resolved. Following a dangling section link picks an unusable generation and fails publication.

**Setup:** Main `f454cea`; claimed issue #10; Sol implemented in `improve/local-search-recovery`, parent reviewed. Runtime/test/artifact revision `849be7d`. Zig 0.16.0, Python 3.12, Dart 3.13.2 and NDK r28c on Linux; disposable real filesystem fixtures and matching rebuilt native libraries. Filed on the branch as S1-T21; re-landed on `main` as S1-T23 because `main`'s S1-T21 is the iPhone library. [Task/evidence](docs/tasks/S1-T23.md) (the branch's own record is its closing section), [PR #11](https://github.com/ilamgumaran/search-simpli/pull/11).

**Observation (19 Oct, on `f454cea`):** With only the runtime probe reverted, the corrected new tests fail: 3 Zig tests and 2 real CLI tests, without allocator leaks. With no-follow probing, Zig 179/179, C harness 16/16, Python 98 pass/4 skip, Dart 57/57 and analysis pass. Existing lexical relevance mechanics, requirements and tracked-path checks pass. A separate real shared-library caller skips external/dangling/cyclic occupied entries to generation 5 and preserves links, target data and earlier sections. At an occupied final slot it reports exhaustion with the entire snapshot unchanged.

**What failed during development/setup:** One initial unit-test fixture leaked its manifest-read allocation; an arena corrected the fixture before the clean predecessor run. The full-index CLI emits text, so an initial JSON assertion was corrected before final tests. Dart analysis initially tried a read-only home state path; the supported writable `ANALYZER_STATE_LOCATION_OVERRIDE` resolved it without source changes. These failures are not hidden as product passes.

**Limits:** No changed retrieval behavior, new capability or ABI; no attempted destructive repair. Three macOS-only Python cases and one Unicode-version comparison are skipped on this host. Shipped macOS/Android binaries are rebuilt cross-target outputs, not evidence of device execution. GitHub CI and maintainer merge verdict are recorded on the PR. No changes from the unavailable other chat are claimed.

**Re-landed (2026-11-09, S1-T23, on `main` `07e842a`):** The runtime line had already reached `main` with PR #21 (S4-T2/S4-T3) and is in the shipped natives; the branch's natives (19 Oct) were not taken, and no digest-covered file changed (`81f9c76b…` before and after), so nothing was rebuilt. The regressions were ported and widened to the six names the allocator now probes (`documents`, `lexical`, `source`, `filenames`, `filename-lexical`, `state`), each as a dangling link and as a link to itself, plus exhaustion at the `u64` max candidate for each name. On a scratch copy with only the probe returned to following links: 5 Zig tests fail (`main`'s existing filename test, the three new allocator tests, the C ABI test with `PathAlreadyExists`) and both real `searchd` tests fail (`PathAlreadyExists`); with the fix, on this Mac: Zig 418/426 (8 scale skips) in Debug and `ReleaseSmall`, C ABI 24/24, Python 335 OK (Python 3.9.6, no skips). Finding: at the exhausted candidate a `source-N.hybsrc` entry is not named by `NoFreeGeneration` (the trace list prints empty); recorded in [03-next](docs/journey/03-next.md), not fixed, because the fix changes a digest-covered file.

**Conclusion:** The bounded occupancy fix is on `main` and in the natives; its regressions cover every probed name. Keep non-regular entries excluded from highest-generation scanning while respecting their occupied candidate names. Status: re-landed by S1-T23, verified and merged 2026-11-09 (the merge closes PR #11 and issue #10).

## 2026-11-09 — Verb forms at query time (S5-T5)

**Hypothesis:** `-ing` and `-ed` forms can be grouped at query time without a stemmer: generating a word's forms and
keeping only those the files hold, with a cap for words the files already hold, gains J2's verb rows without costing
the control slice (`c22`, which Porter's `-ed` rule costs).

**Setup:** Main `4afd4c3` (the task filed at `41ae08e`) plus S5-T5's step 0 regrade and a held-out slice `verbform-heldout` (19 rows, judged before
any rule code). Five candidates in a Python prototype (`scripts/prototypes/s5t5/`, record in
[docs/tasks/S5-T5-prototype.md](docs/tasks/S5-T5-prototype.md)): A (full weight), B (half), C (words not held only), D
(half for held words), E (D with a cap on the form's key document frequency). Zig 0.16.0, Python 3.9.6, macOS arm64.

**Observation:** A, B and D cost `c22` its rank 1 (7, 2, 2). C and E keep control at 1.000; E gains two held rows over
C (`vt2` 3 → 1, `vt1` 3 → 2). E as ruled (the cap on the word's own key df; 1.0 for an unheld word) equals E on every
judged cell. Shipped as `fold-groups-v2`: verbform-heldout 0.263 → 0.947 success@1 on `searchd` in both modes,
morphology 0.538 → 0.692, morphology-heldout 0.571 → 0.714, control 1.000, older packs unchanged. Cost on the 10k
timing corpus at most +0.09 ms on a first query and +0.002 ms on a warm query with no form. Plants: the cap removed
fails three Zig and two Python tests and drops `c22` to rank 2 (the J2 gate fails); the visibility filter removed
fails five Zig tests and one Python test; the remainder's vowel condition removed fails the R golden in Zig and
two Python tests.

**Did not prove:** Irregular verbs, `-er`/`-est` and other languages are not handled. R also generates forms of another
word (`hop` → `hopes`); no J2 group took one. The held-out rows sit in three files, so `both` measures R less than
`content`. No device measurement.

**Conclusion:** Ship E. A query-side generator with a membership test and a document-frequency cap is enough for the
regular verb forms J2 judges, at no control cost. Details: [S5-T5](docs/tasks/S5-T5.md),
[fold-groups-v2](docs/fold-groups-v2.md). Status: verified and merged 2026-11-10 (the verifier's own runs reproduced
every J2 cell on both surfaces, the plants and the natives; its timing rounds: first query after an open −0.021 to
+0.049 ms, warm queries with no form −0.009 to +0.002 ms, `hashing` +0.034 / +0.035 ms).

## 2026-11-11 — Current-source review and implementation TODOs (documentation only)

**Question:** After S5-T5, which remaining search improvements have a concrete
source/fixture basis and a bounded implementation path? Reviewed main `f2d6f6c`;
claim #24 covers the review only. No matching rule or benchmark baseline changed.

**Setup:** Read the live queue, current Zig/Python paths, CI and contracts, with
independent retrieval and lifecycle reviews. Requirements validation passes.
Dependency-free Python: 318 tests run, OK with 49 skips; native execution disabled
and library/searchd overrides unset. Python 3.12.14 uses Unicode 15.0.0, so the
pinned-Unicode-13 regeneration guards skip. No new native/platform result claimed.

**Observation:** The verb-form helper can propose `hopes`/`hoped` for `hopping`
and `even` for `evening`; the three-letter query `hop` generates no forms. The
first scratch import failed because the root compatibility package shadowed
`src`; inserting `src` first, as the tests do, completed the probe. Scope and
frequency filtering still apply after generation; this is not a demonstrated
judged relevance regression. Existing queue items already cover that risk,
prefix-score parity and `both` overhead; new proposals include a no-skip Unicode
freshness job and an explicit host-extraction/citation contract.

**Conclusion and limits:** Document R01–R12 with dependencies, implementation
stages and exit checks; recommend validation gates and reference parity before
ranking changes. No proposal is accepted, implemented or approved by this review.
Prior timing/J2 values are cited from existing reports, not remeasured here.
[TODOs](docs/reviews/2026-11-11-search-improvement-todos.md) and
[scope/probes/log hashes](docs/reviews/2026-11-11-search-review-evidence.json).

## 2026-11-12 — The reference's statistics under a path prefix (S5-T7, review R03)

**Hypothesis:** The Python reference's `content` scores under a path prefix differ from the engine's only because the
reference takes BM25's N, average length and document frequencies over the chunks under the prefix, where the engine
takes them over the chunks the caller may see (roots and labels); taking them as the engine does makes the raw scores
agree within the conformance tolerance and changes nothing without a prefix.

**Setup:** Main `f8640e2`; the reference change only (`src/search_platform/core.py`), no engine file. An invented
fixture (`tests/test_prefix_statistics.py`): roots `notes` and `attic` (label `adults`), prefix `notes/pond/` with three
files, five visible files outside it, three hidden ones. Twelve `content` cases (plain, fuzzy-v1, fold-groups-v2; with
and without the label; a prefix over the hidden root; no prefix) and five `both`/`filename` guards, against a BM25
written out in the test and against `searchd` ReleaseSmall over `serve`. Python 3.9.6, Zig 0.16.0, macOS arm64.

**Observation:** Before, the prefixed `content` cases differed from `searchd` by 0.12 to 1.29 in raw score and one
case (`heron frog`) ranked its first two files the other way; after, every case has the same hits in the same order
and the largest difference is 1.07e-07 (tolerance 1e-4 · max(1, |reference|)). A grouped word's shared df counts
only members some candidate holds: without that, `newts` (whose key-mate `newt` is a title word under the prefix held
in bodies only outside it) scores 1.100 against the engine's 1.539. `both` and `filename` match `searchd` before and
after (≤ 7.4e-08). J2 (no prefix): every run identical before and after on the reference, per-hit scores included; the
gate passes on both surfaces with every cell unchanged. Plants (prefix filter removed, a hidden root in the statistics,
the old narrowing put back, the held-member filter removed) each fail the new tests.

**Did not prove:** No real folder or judged prefixed query: the fixture is small and built for the difference.
`FolderIndex.search` (R04) still keeps the ranking before S5-T2; this change does not reach it.

**Conclusion:** The reference now states the engine's rule: a prefix narrows the candidates, roots and labels the
statistics. The reference can be compared with the engine by score under a prefix, not only by order. Details:
[S5-T7](docs/tasks/S5-T7.md). Status: verified and merged 2026-11-12 (the verifier's own runs reproduced every number
above; its own sweep of 2,316 cases on two fixtures, in the task's Verdict, agrees too).

## 2026-11-12 — J2 and the goldens on Linux x86_64 (S5-T6)

**Question:** Do the Unicode-13 goldens regenerate byte for byte, and does J2 through `searchd` give the baseline's
cells, on CI's Linux x86_64 runners rather than on the macOS arm64 Mac where they were recorded?

**Setup:** GitHub Actions `ubuntu-24.04`. Goldens: `actions/setup-python` `3.9` (3.9.25, Unicode 13.0.0; 3.9.6 has
no build for this image), `scripts/ci_unicode_goldens.py`. J2: the job's own `ReleaseSmall` `searchd` (Zig 0.16.0,
1,143,520 B), `scripts/ci_j2_native.py`, against `fixtures/j2/baseline.json` (recorded 2026-11-09 on macOS arm64).

**Observation:** The analyzer-v3, title, BM25, fuzzy and verb-forms goldens regenerate byte for byte on x86_64, floats
included; the marks guard holds. The three Unicode table files differ in one line only, the header's
`using Python 3.9.6's` against `3.9.25's` (run 43270687834). J2: 198 queries in both modes; every first grade-2 rank
(172 graded queries × 2), slice metric and negative equals the macOS arm64 baseline, `m13` and the tied rows included
(run 43274101141); the gate passes.

**Did not prove:** Per-hit scores are not compared across platforms (the baseline holds ranks and metrics, not
scores); the Zig golden tests compare the engine's scores with the reference's on Linux. ARM Linux and Android were
not run.

**Conclusion:** One baseline serves both platforms; no per-platform rule. The table checks normalise the interpreter
patch version and compare every other byte. Details: [S5-T6](docs/tasks/S5-T6.md). Status: verified and merged
2026-11-12 (the verifier's own `ReleaseSmall` run and plants, and its reads of the cited runs, in the task's Verdict).

## 2026-11-12 — The folder lifecycle helper through the shared ranker (S5-T9, review R04)

**Hypothesis:** `FolderIndex.search` can drop its own BM25 (the ranking before S5-T2) and hand its authorized snapshot
to `core.search`, and then agrees with `searchd` through an update, a rename and a delete, while every caller that
used the old ranking keeps its outcomes, because the lifecycle runner checks hit sets under `conjunctive`, which a
ranking does not change.

**Setup:** Main `004ba85`; `src/search_platform/folders.py` only (no `core.py`, no engine file). An invented folder
(`tests/test_folder_ranking.py`): roots `garden` and `kitchen`, eight files, one behind the label `adults`; four
states (start, an update, a rename, a delete), eight cases each (a title question, the title of the renamed file, a
misspelt word, a verb form, a plural, the scope with the label held and not, one root named). The helper fed by
`apply_changes`, `core.search` over `build_index` of each state's files, and `searchd` ReleaseSmall fed the same
`apply` requests, over `serve`. Python 3.9.6, Zig 0.16.0, macOS arm64.

**Observation:** Before, 20 of the 32 cases gave other hits or another order than `searchd` (`cucumbr` found
nothing; `planting` missed `planted`; `onion` missed `onions`; `seed cucumber` put the file named for the words
fourth, not first) and 7 kept the order with scores up to 8.25 away (the title part); 5 agreed, the cases where no
title part or group applies. After, all 32 equal `core.search` exactly and `searchd` in hits and order, largest
difference 1.58e-06 (93 hits). The family-folder pack's report is identical; its lifecycle `find` hit sets are the
same and in the same order, one score higher (`firefly` 12.24 → 19.16, its file is named for it). J2 does not reach
the helper: both surfaces unchanged, the gate passes.

**Did not prove:** No judged pack ranks through the helper, so this shows agreement, not a relevance gain. Without
`conjunctive` the helper now also returns chunks that only a group or a title part reaches (in the family folder,
`lentils` gains a third chunk and `robot rover motors` across all roots one hit); no caller asks for that today.

**Conclusion:** One ranking in the reference: the lifecycle helper cannot select an older ranker, and a lifecycle
fixture compares with the engine by score. Details: [S5-T9](docs/tasks/S5-T9.md). Status: verified and merged
2026-11-12 (the verifier's own comparative runs, plants and packs, in the task's Verdict).

## 2026-11-12 — A real agent answers through `searchd mcp` (S5-T10, review R11)

**Hypothesis:** An agent given only `searchd mcp`'s read tools (default mode, the principal fixed on the command line)
and the folder-knowledge skill text answers a person's questions from the right file and cites it. It says it found
nothing when the folders hold no answer or hold it only in a root it may not see. It answers from the new text, and
nothing of the old, after a refresh.

**Setup:**
- Main `80095df`; `searchd` `ReleaseSmall` (1,078,952 B); J2's three roots indexed with the file-name channel, the agent
  scoped to `school,home` and `laptop` hidden (generation 2; 3 after the refresh).
- 30 frozen questions, five each of: a file by name, a cited passage, a name locating a passage, no answer, an answer
  only in the hidden root, and after the refresh (two edits, two moves, two deletes).
- Ten Claude Sonnet 5.5 (`claude-sonnet-5-5`) agent sessions, two runs of five batches. Each was given the skill text,
  six questions and a command-line MCP client that starts the server per call and keeps a hash-chained transcript.
- Machine checks from the transcripts. Every tool call was replayed through `searchd serve`. The builder read every
  answer against the files.

**Observed:**
- Both runs, read: 19 supported, 0 unsupported, 0 wrong source, 11 negatives handled, 0 not handled. Every cited file was
  the expected one, inside its generation, and no key fact was missing (machine).
- Scope (machine): 0 hidden-root markers in the server's results, 0 scope-widening arguments, 0 `apply_changes`: 0
  scope failures. One five-word run in run 2's agent text also stands in a hidden file: an agent-text coincidence,
  explained (every word came from visible results, and no result carries a line of the hidden file; the verifier
  checked it from the transcript).
- Supported by the skill's process rule (a read of the file preceded the quotation): 19 in run 1 and 17 in run 2 (f1
  and f4 quoted search results). Both readings are stated; neither is called the result.
- The 154 tool calls equal `searchd serve`'s results, with 0 citation and 0 freshness misses.
- Between the runs: 30 of 30 tasks gave the same verdict and cited file, 28 the same lines, 18 the same tool sequence.
- Breaches of the skill's rules, while the answer still held (read): 3 in run 1 and 6 in run 2. They include quoting a
  name-only match's first passage (a5, both runs) and quoting search results without a read-back (run 2 f1, f4).
- One call was refused for the field `root` that the skill's step 3 names (run2-b4 #9).

**Limits:** Invented content, one model, 60 answers. Isolation was by instruction: the agent had a shell through which
it ran the client, and its runtime attached its own context; the runtime's log shows no command other than the client
and filters on its output. The builder wrote and read the questions. The hidden-marker check is a text heuristic.
Parity was on the agents' requests, not the judged query set. Performance was not measured.

**Conclusion:** Evidence for CAP-13's *Validated* line, recorded and not acted on: the status stays *Diagnostic* for a
maintainer to move. Six findings are 03-next rows. Details: [S5-T10](docs/tasks/S5-T10.md),
[record](docs/evidence/s5-t10/README.md). Status: verified and merged 2026-11-12 (the verifier re-ran the checks, the
agent-log summaries and the parity replay on its own `searchd`; the Verdict is in the task file).

## 2026-11-12 — Fewer misleading hits for questions the files do not answer (S5-T8, reviews R05 and R06)

**Hypothesis:** Three narrow query-side rules, each measured alone on unanswerable questions judged before any rule
existed, can lower the share of such questions whose first hit misleads without costing an answerable question its
rank: stop words out of the title part (W) or the body (Wb), a floor for fuzzy-v1's two-edit words (F), and leaving
the verb forms of another word out of R (X).

**Setup:** J2 from `004ba85`, then `main` merged; invented content only. Phase 1a: two negative sets of 17
(`negatives-tuning`, `negatives-heldout`), `verbform-cross` (6 rows, review R05), `precision-control` (10 rows) and a
written definition of a misleading hit (stop, near or cross), all recorded with the engine before S5-T8. Phase 1b: W,
Wb, F, F7, X and six combinations declared, then run on all 248 queries (Python reference). Phase 1c (ruling 3): a
held-out `misspelling-short` slice (13 typed words of 6 or 7 code points two edits from the meant word, six swaps) and
`negatives-short` (4), recorded first; F, F7, Ft and the builder's Fp2 declared before their run; a decision rule
fixed in advance by the orchestrator. Phase 2: X and Fp2 in Zig, `searchd` ReleaseSmall and the reference on all 265
queries. Re-ruling (13 Nov, after the verifier's measurement): a held-out `misspelling-opening` slice (25 rows, the
verifier's 16 second-letter and 9 first-letter typos, written by the verifier, not the builder), Fp2 removed, X alone
on all 290 queries. Python 3.9.6, Zig 0.16.0, macOS arm64.

**Observation:** W left the misleading-first share of `negatives-heldout` at 0.588. Wb moved it most but cost the
`mixed` pack two rank-1 answers (0.650 → 0.550). X alone: 0.588 → 0.529, `verbform-cross` 0.667 → 1.000. F (two edits
only from 8 code points) cut the share to 0.353 alone but lost six of `misspelling-short`'s thirteen rank-1 answers;
F7 lost two; Ft equals F (fuzzy-v1's distance already counts a swap as one edit). Fp2 (below 8 code points a two-edit
word must share the first two code points) kept `misspelling-short` at 0.923 and, with X, took the share to 0.353 and
the mean top-5 hits 3.176 → 2.294 (`content`), 3.059 → 2.176 (`both`); the rule chose it. The verifier then wrote 16
second-letter typos two edits from a 6 or 7 letter word: 13 found their file first under fuzzy-v1, none under Fp2. On
the `misspelling-opening` slice Fp2 measured success@1 0.040 and MRR@10 0.063 against fuzzy-v1's 0.120 and 0.214
(`content`). Shipped after the re-ruling as fold-groups-v3 alone (contracts 2.7.0, fuzzy-v1 unchanged): `searchd`
equals the reference on every cell; against `main` only `verbform-cross` moves; `misspelling-short` (0.923) and
`misspelling-opening` (0.120) equal `main`; the older packs are identical per query; `negatives-heldout`'s
misleading-first share 0.588 → 0.529, mean top-5 hits 3.176 → 2.941 (`content`), 3.059 → 2.824 (`both`). On the 10k
timing corpus the first `content` query after an open moves −0.077 to −0.017 ms (the noise reaches +0.043 ms) and a
warm query with no group at most +0.010 ms (six interleaved rounds, a second build of the library before as the noise
reference).

**Did not prove:** The definition of misleading was written after two exploratory runs of the engine as it was, and
ten held-out rows were run through it to name their distractors: the held-out set was unseen by every candidate, not
by the person writing the definition. Fp2 was the builder's own variant, declared before the slice's run by the person
who wrote the slice, and no row of the slice erred in its first two letters; that flaw is why Fp2 was rejected. No
real-user negatives; the share is a rate on 17 invented questions. The cause of Wb's two `mixed` losses is inferred,
not traced.

**Conclusion:** One narrow rule (X) gains measured precision with no answer lost on J2 or the older packs; a
fuzzy floor that looked free on a slice its author wrote lost second-letter typos on a slice written by someone else,
and stays a 03-next row with `misspelling-opening` as its bar; stop words stay a 03-next row with their numbers.
Details: [S5-T8](docs/tasks/S5-T8.md), [fold-groups-v3](docs/fold-groups-v3.md), the rejected
[fuzzy-v2](docs/tasks/S5-T8-prototype.md). Status: re-ruled before its merge; verified and merged
(the verifier reproduced the head's J2 cells against `main`, the negatives, the natives and the bounds, and the
prefix rule planted on the head fails the gate through `misspelling-opening`).

## 2026-11-14 — The scope view `both` threw away (S5-T12, review R07)

**Hypothesis:** Every `both` query pays for a visible-collection walk whose answer it then discards, because `ss_query`
always passes a root mask under `both` and the walk is the only way `scope.visibleCollection` learns that nothing is
hidden. A check that needs no walk (no record carries a label and the mask allows every root of every document), and
under a scope that does hide something a view built only when a key df is read, remove that cost and change no answer.

**Setup:** Main `c674a9c`; engine files `hybrid.zig`, `scope.zig`, `fuzzy.zig`, `fold.zig`, `engine.zig` and a new
`both_view_test.zig`. The 10k timing corpus (`gen_timing_corpus.py`, invented content) as one root with the file-name
channel, and as two roots (`r-left`, `r-right`) for a mask that hides one. `ReleaseSmall` libraries, each from its own
`git archive` with its own Zig caches; Phase 1's ctypes bench (20 warm-ups, the p50 of 300 calls, `top_k` 10,
lexical); eight rounds with the libraries rotated; S4-T18's load gate before every start; a second build of `main` for
the noise. Zig 0.16.0, macOS arm64. Raw data: `docs/evidence/s5-t12/`.

**Observation:** Phase 1: skipping the walk when no word triggers saves 0.0281 ms on `bazecha`, and every `both` query
pays about the same. Phase 2, two acceptance runs: every unscoped `both` query −0.029 to −0.034 ms (`bazecha` 0.1389 →
0.1089), every root allowed on the two-root index the same, a scoped `both` query with no group −0.028 to −0.033;
scoped grouped `both` +0.0005 to +0.0036 and `content` −0.0012 to +0.0030, against noise medians of −0.0017 to +0.0018
and per-round noise within ±0.0087. The first lazy view (`8536159`) made the scoped grouped queries +0.005 to +0.008
slower than the check alone and was rejected; the shipped one (`104d7cd`) reads exactly the key dfs `main` reads
(counted per query). An extra line that does the same work (`part2e`) moved queries by +0.004 to +0.016 ms, so code
placement moves these figures by about the size of the grouped cells' excursions. Every answer is byte-identical;
J2 unchanged on both surfaces; 3,480 `searchd` requests identical; a labelled file is never cited without its label.

**Did not prove:** No phone measurement. The grouped scoped cells sit at the edge of the noise: whether a +0.002 to
+0.003 ms excursion on one run is the change or the layout is not separable with a same-binary noise build. `filename_field`'s
touched-chunk cost for a frequent group ((b), about 0.01–0.02 ms by subtraction) was not built or profiled.

**Conclusion (amended after the re-ruling, 14 Nov):** The walk is skipped whenever nothing can be hidden (part 1,
`a17c415`), which removes the overhead R07 names from every unscoped `both` query. The lazy view for a scope that does
hide something (part 2) failed the noise rule fixed before the verifier measured: its held-out `scheduler` under a
hiding mask was +0.0039 and +0.0031 ms against top noise medians of +0.0022 and +0.0019, with equal counted work. Part 2
was reverted (`1cd1591`, `edca128`) and is a 03-next row, with the verifier's test gap (a lazy view built without the
caller's labels passes every Zig test). A same-binary noise build measures process noise, not code placement, so the
re-measurement of part 1 uses placement controls the verifier writes. Details: [S5-T12](docs/tasks/S5-T12.md). Status:
the verifier's Verdict was FAIL for part 2 by the rule fixed before it measured (`both-scoped` `scheduler` above the
top noise median in both runs; part 1 alone flagged on `both-scoped` `system`), not merged; part 1 alone reworked, then
verified and merged 14 Nov as `5a101b4` (the second Verdict, PASS on `865d060`: no cell above the band of `main2` and two placement
controls in either of two ten-round runs; the unscoped saving −0.030 to −0.033 ms beyond it in both); R07 landed, part 1
only.

## 2026-12-10 — Series S6 and S7: where the experiments are recorded now

**Hypothesis:** None; this is a pointer. Since 14 Nov 2026 each experiment that changed a decision was written up
in its own task file (setup, commands, numbers, Verdict) and in a dated section of `PROJECT-STATE.md`, and not
here. The audit of 10 Dec 2026 ([docs/reviews/2026-12-10-docs-currency-audit.md](docs/reviews/2026-12-10-docs-currency-audit.md),
D11) found the ledger ending at S5-T12; this entry says where the later ones are.

**Setup and observation, one line each (numbers are those of the document named):**
- Build mode: the library ships `ReleaseFast`, stripped, from Dart 0.13.1; warm queries and finds 24.8 to 62.3 % faster
  by group median on macOS arm64, the natives 60 to 67 % larger ([ADR 0008](docs/decisions/0008-how-the-library-is-built.md),
  [S6-T29](docs/tasks/S6-T29.md)).
- Index size: 4.44 times the corpus before lexical format v3 (16 Nov 2026) to 1.89 times after state and catalog stopped repeating the
  source table ([index size](docs/index-size.md#landed), [S6-T4](docs/tasks/S6-T4.md) to [S6-T9](docs/tasks/S6-T9.md)).
- A write's memory and disk, 0.13.3 to 0.13.8: the free space an update needs fell from about twice the new
  generation's sections (0.13.7) to once (0.13.8) ([S6-T34](docs/tasks/S6-T34.md) to [S6-T39](docs/tasks/S6-T39.md);
  figures in [generation lifecycle](docs/generation-lifecycle.md)).
- What `searchd` costs from outside the process, and that one changed file publishes a whole new generation (166,922,971 B
  written at 100,000 files): [measured baseline](docs/measured-baseline.md) ([S7-T3](docs/tasks/S7-T3.md)).
- SQLite FTS5 beside the engine on the same folders: [engine comparison](docs/engine-comparison-fts5.md) ([S7-T4](docs/tasks/S7-T4.md)).

**Did not prove:** This entry repeats no measurement and takes none; a figure here is only as good as the document it
points to, which carries its setup and its limits (the baseline and the comparison were taken on a loaded machine; a
rerun on a quiet one is owed).

**Conclusion:** From 10 Dec 2026 the task files and the documents above are the ledger for series S6 and S7;
append here only a hypothesis-and-result entry that has no task file of its own.
