# Lexical-first query expansion and mini vector lookup

Experimental Zig implementation. Existing query, evidence, MCP, C ABI and on-disk corpus formats are unchanged. This proposal is not approval to ship a stable contract or change default ranking.

## Try it

Given a normal Search Simpli index:

```sh
searchd expand INDEX 'cordless drill' --alternate 'battery powered drill'
searchd expand INDEX 'cordless drill' --rules rewrites.json
searchd expand INDEX 'portable power drill' --rules rewrites.json \
  --mini-vector demo-2d drill-tool '[0.99,0.05]' --top-k 5
```

Example `rewrites.json` (illustrative vectors, not model embeddings):

```json
{
  "version": 1,
  "model": "demo-2d",
  "dimensions": 2,
  "rows": [
    {
      "query": "cordless drill",
      "alternatives": ["battery powered drill", "cordless drill driver"]
    },
    {
      "query": "mobile drill",
      "intent": "drill-tool",
      "vector": [1, 0],
      "alternatives": ["battery powered drill"]
    }
  ]
}
```

- **Strict lexical pass first.** Search the original analyzed tokens, with no fuzz/fold rewrite on the first pass. Keep original body hits and their order. Unlike the legacy query, this experimental evidence path does not rank by filename or path title: a title-only match is navigation, not evidence. No rule file or vector calculation is needed if they fill top-k. The opt-in command returns a separate JSON schema with a citation, actual passage, `origin`, and `matched_query` for each hit.
- **Fallback order.** If there is room, caller-supplied alternatives win. Otherwise try an exact whole-query equality rule in the supplied table. If no full-query rule applies, optional rows with `"kind": "token"` replace one exact whitespace-delimited token at a time, preserving all other input (including numbers and qualifiers). Only then, when explicitly enabled, try the local vector lookup. Search alternatives as separate lexical queries under the same search scope; append only unseen chunks. Existing word-folding and spelling expansion on the original query can fill any space still left. Scores are within-pass lexical scores, not comparable across origin tiers. This first policy does not expand if original lexical hits fill top-k, including broad partial-token matches. A measured follow-up could reserve a small candidate budget without moving high-confidence original hits.
- **No model in the core.** The caller can supply alternate query strings from an LLM, a curated catalog, or its own rewrite service. The exact rule table needs no embeddings or model. For vector-based suggestions the caller supplies a vector from the table's model and a trusted intent key that captures protected constraints such as entity, model number, dimensions, dates, units, and negation. The engine cannot infer that equivalence on its own. Rule tables are caller-controlled and should be curated.
- **Small local option.** `--mini-vector` picks an eligible rewrite row by scanning signed byte vectors. Rows with a different intent never compete. Invalid vectors are refused; near ties abstain. At 384 dimensions, 1,000 packed vectors use 384,000 bytes (375 KiB) for vector values alone, not including metadata and temporary JSON/f32 parsing. Caps: 2,048 rows, 384 dimensions, 4 MiB input, four alternatives, 100 hits. Minimum similarity and a runner-up margin in the table are tuning knobs, not correctness guarantees. This implementation is an in-memory **rewrite lookup**, not a persisted document ANN index or a trained/autopopulating cache.
- **Evidence stays fresh.** A vector neighbor suggests text; it does not supply evidence. Every hit comes from a new lexical lookup on the same opened snapshot. No cached passage or generated answer is returned. A rewrite-only hit may not satisfy the original intent, so treat it as candidate evidence, not entailment. In a future persistent host cache, separately key by embedding/rewriter version, intent/scope and policy; do not share tenant query text or embeddings by default.

## Provider boundary

The Zig engine accepts bounded alternatives and has a lazy fallback callback. Use **off** (the default/legacy commands), **local** (optional table and compact vector lookup), or an external host that returns approved alternate queries through the existing input seam (`--alternate` today). No cloud SDK, credentials, or automatic data transfer were added. An external adapter should retrieve **rewrite records**, verify scope and exact intent constraints before using a neighbor, and pass only alternate strings to the core. Apply provider-side prefiltering where supported and validate again locally; refuse unknown/mismatching scope, version or intent. A host adapter should return no alternatives on a provider timeout or no eligible result, preserving the original lexical path. The experimental CLI refuses malformed explicitly selected local configuration rather than silently skipping it.

Potential adapter backends: [Google Cloud Vector Search](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/vector-search/filtering), [Amazon OpenSearch Service k-NN](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/knn.html), [Azure AI Search vector filters](https://learn.microsoft.com/en-us/azure/search/vector-search-filters). Check version-specific filter semantics before shipping. Keep corpus/document-vector ingestion and cloud document retrieval separate from this feature, under [CAP-21](../requirements/cap-21-host-supplied-vectors.md) or a follow-up contract.

## Acceptance and follow-up

Run core tests with Zig 0.16.0 and the CLI tests against a built native binary:

```sh
zig test zig/src/core/query_expansion.zig
(cd zig && zig build -Doptimize=ReleaseFast)
SEARCHD_BINARY="$PWD/zig/zig-out/bin/searchd" \
  python3 -m unittest discover -s tests -p test_query_expansion.py -v
```

Before shipping, compare strict lexical and the enabled path on the existing no-loss suite and frozen held-out cases. Report incremental evidence recall on vocabulary mismatches, regressions on exact names/SKUs/units/dates/negation, cross-scope exclusions, p50/p95, parsing and packed-table memory separately, and benefit with the chosen embedding model. Then decide whether a long-running versioned compact cache, first-class MCP/C ABI request fields, and provider integrations are worth their complexity. The benchmark in PR #26 used invented vectors and cannot establish a production threshold.
