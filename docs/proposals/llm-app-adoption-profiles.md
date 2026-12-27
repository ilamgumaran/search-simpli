# One evidence API for local and enterprise LLM apps

**Status:** recommendation for review; reviewed against `030dfa61` (0.13.10).
This does not add a capability, approve runtime work, or create a second task
queue. Fold accepted contract points into [S7-T5](../plans/2026-12-06-local-context-retrieval-plan.md)
and keep the existing step-6b approval. The [earlier evidence proposal](s7-t5-evidence-and-answer-replay.md)
owns the detailed contract discussion. This note makes the app integration and
resource tradeoffs concrete.

## 1. Give apps one obvious retrieval tool

Make the default read-only MCP integration one evidence tool, preferably the
existing `search_knowledge` entry point or a versioned successor. Keep
`find`, `scan`, `outline` and `read_span` available for specialist callers.
An app should not need to pick a sequence of tools to get a first answer.

- The host sets allowed roots and labels. File, path, kind and time restrictions
  narrow that scope; unsupported restrictions fail rather than widening it.
  Unknown modification time is not a match for a time filter.
- Return ordered, verbatim passages with read-back locators, a snapshot or
  freshness marker, and scoped coverage. Return navigation separately.
  Distinguish complete search with no evidence, incomplete search with no
  evidence, and usable evidence from a partial search. Trimming a packet to its
  byte budget must not be reported as an ingestion failure.
- Keep lexical exactness for identifiers, file names, numbers and quoted phrases.
  A filename-only hit is useful navigation, not support for a factual answer.
  Expose enough provenance to verify citations without echoing restricted paths.
- Keep a single versioned result schema across the supported surfaces. Test
  MCP initialization, tool discovery, and actual `tools/call` over stdio in a
  client. Compare the effective scope and evidence with CLI and JSON-RPC for
  equivalent requests; test direct and indexed implementations separately,
  never silently replacing an unexpressible request with a wider one. MCP
  already emits text and structured representations; measure serialized bytes
  separately from what the host renders to the model and do not feed both copies
  to the model ([MCP server](../mcp-server.md)).

**First acceptance slice:** use small invented fixtures separate from the frozen
suites. A developer finds the exact error code and cites the matching log line
despite a near match. A document assistant finds both required passages from two
sources under the cap and verifies both citations. A support assistant gets
incomplete coverage for a pending source; a separate out-of-scope decoy must
never appear in passages, navigation or disclosure counts. Include the same
negative query on a fully searched corpus to distinguish the two statuses.
Engine tests assert retrieval, citations, budget, coverage and scope, not model
wording. A pinned local-model replay, if approved separately, reports grounded
answers, qualified abstention and actual input tokens; it is not assumed to be a
release gate.

The [tuning baseline](../local-context-score.md) has complete evidence as asked
for 17/38 direct and 23/38 indexed questions. Track expressibility separately
from evidence recall and keep the 181-question regression control unchanged.
Use fresh blind cases before claiming a held-out gain. The
[paired replay](../evidence-pack-replay.md) found no required part lost at
4,096 versus 6,000 bytes on 70 tuning requests; it is not a reason to change
the runtime default.

## 2. Keep the local profile small, including while it writes

Default to offline CPU-only lexical retrieval: direct for one-off folders,
indexed for repeated use, with no mandatory model, network, vector sidecar or
background index. Make optional ranking paths default-off. A folder is not
small just because it has few files; benchmark bytes and vocabulary as well as
file counts.

- Run a repeatable reference benchmark on modest hardware (proposed first
  target: 4 CPU cores, 8 GiB installed RAM, no accelerator). Use natural and
  term-heavy corpora at 10k and 100k files with an explicit resource budget set
  after a clean baseline. Separate cold open, steady-state read, bulk build,
  one edit, no-op rescan, and reads during writes. Publish p50/p95, CPU time,
  peak and steady resident memory or physical footprint (name which), bytes
  read/written, index/scratch size and time until edits are searchable. Include
  exact hits, misses and fuzzy fallbacks. Do not present Mac or synthetic
  figures as Linux or phone measurements.
- [S6-T48's encoded handle](https://github.com/ilamgumaran/search-simpli/blob/task/S6-T48/docs/tasks/S6-T48.md)
  is worth pursuing: about 8 MiB held after queries versus roughly 212 MiB at
  open for the decoded handle on the term-heavy 24k-file Mac test. The candidate
  paid 22–48% in query groups that triggered fuzzy scans. Verify the complete
  read path, footprint and recall before shipping, and benchmark a bounded
  fuzzy fallback with an explicit indication when it exhausts its budget.
- Decide D9 (no-op publication) and D10 (retention) before changing the index
  format. The [same-workload FTS5 comparison](../engine-comparison-fts5.md)
  measured about 167 MB written by a 100k-file no-op; one changed file wrote
  about 167 MB versus about 0.3 MB for FTS5 in that benchmark. This is a reason
  to measure and reduce writes, not to replace the Zig core. Prototype a
  bounded, searchable delta only if simple changes miss the resource targets;
  exercise publication and interrupted updates without dropping a readable
  generation.

## 3. Make the first integration easy; scale optional features independently

- Release checksum-verified CLI binaries for supported targets alongside the
  source build. Verify install and first cited result from a clean machine; the
  five-minute example should show both a working question and an incomplete
  result. Do not change mobile artifact or freshness gates.
- Follow S7-B1 for source text units with typed locators, then optional PDF/DOCX
  extraction (page/section citations). Keep the Zig core dependency-light. A
  Rust helper can be a desktop producer; embedded hosts can supply the same
  units without launching a helper.
- For a larger deployment, keep the same evidence API but allow host-enforced
  identity and access scope, per-request work bounds, bounded concurrency, and
  opt-in hybrid retrieval through a local or managed vector adapter. No
  provider is required by the default. Benchmark exact-first caller alternates
  with a reserved budget against the lexical baseline, scoring evidence gains,
  scope/qualifier mistakes and latency. Do not merge PR #27 as-is.
- If repeated retrieval justifies a cache, start with an opt-in shadow test of
  rewrite-plan reuse, not answer reuse. Bind reuse to scope and query/filter/
  analyzer versions, preserve IDs, dates and negation, and retrieve citations
  fresh against the current view. Require no unsafe reuse in the test set and
  a measured end-to-end latency or CPU win after counting misses. Enterprise
  load testing should include concurrent reads and updates, isolation, and
  time to fresh evidence, not QPS alone.

**Suggested order:** review the S7-T5 draft and the MCP acceptance matrix first.
Distribution work and the local baseline can proceed independently if approved.
Stage optional document extraction and enterprise retrieval behind the same
contract; only advance each feature once its own quality and cost are measured.
