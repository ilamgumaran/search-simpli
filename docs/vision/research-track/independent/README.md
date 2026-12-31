# Independent research register

Status: proposed research. Started 27 December 2026. Repository baseline: `94814feabbc0efb0b1adfc2398eefcaf91a1e0ef`.

This register holds independent investigations alongside the repository's [research track](../README.md), not in place of it. It is a research and review record for choosing one implementation at a time. Nothing here is a maintainer decision, a production specification or approval to change the index. Keep negative results and limits alongside promising results.

## Goal

Deliver the right, attributable evidence to an LLM with the least sustainable CPU, memory, writes and context bytes, from a phone or embedded app to an enterprise host. Optimize cost per correctly grounded answer, not simply search latency. Keep the Zig core small, stable and understandable. Optional resources must improve a measured workload, not become a requirement for every local search.

## Results and backlog

| Priority | Question and independent record | What we know | Next gate |
| --- | --- | --- | --- |
| 1 | [Bounded complementary evidence packing](2026-12-27-evidence-packing.md) | Exact optimizer checked against exhaustive oracle; greedy close. S8-T43 independently reproduced, added a labeled rank-fill control. No real answer-quality proof. | VQ-385/VD-84, independently authored source-span cases and same budget. Host-only first; compare rank-fill, labeled fill, neighbors, greedy and exact. |
| 2 | [Exact statistics for incremental updates](2026-12-27-delta-statistics.md) | Two correct count methods match a fresh map; eager is cheaper in toy if forward incidences exist. HYP-2 not decided. | Recover exact incidences without source; real section/overhead sizes; fair write/query comparisons and crash oracle. No format switch. |
| 3 | Protected query weighting: [independent diagnostic](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8113799686), [S8-T42](../../../tasks/S8-T42.md) | L80 collisions in 6 of 7 invented pairs; generated text gain alone cannot justify erasing function words. | VQ-384, fresh independently written cases. Protect negation, comparisons, temporal words, quoted words and identifiers. Compare soft weighting vs current ranking; hard drop is a control. |
| 4 | Compact morphology and semantic matching: [initial experiment](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8100295611), [polarity diagnostic](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8107565771), [HYP-8](../hyp-8-a-small-layer-of-meaning.md) | Four corpus-taught layers failed their registered gates. Prefix-only Tamil result is a signal, not a win. Context similarity accepts opposites. | VQ-383 with independent Tamil authors; protected word forms and exact current baseline. Do not retune frozen sets. |
| 5 | Bounded host reranking: [model cost review](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8113799686), [S8-T40](../../../tasks/S8-T40.md) | Published small models help by rank fusion, no clear commerce gain; uncompressed encoded entries can be much larger than model weights. | Host-only top-K rerank against full list and lexical baseline; account for lost recall outside candidate pool; no mandatory dependency. |
| 6 | Purpose-bounded stopping and elastic resources: [PBES proof](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8037807295), [HYP-5b](../hyp-5b-where-the-warning-is-rare.md), [HYP-6](../hyp-6-a-target-that-moves.md) | Safe result under declared bounds; general savings not established, costly grids deferred for review. | Named expensive remote or resource-pressure workload. All-arrival correct-and-complete-by-deadline, actual whole-plan costs. |

These are the independent reviewer's research priorities only. Existing [design order](../../design/order.md), the maintainer's decisions and the project's open questions govern implementation.

## Method for each new record

1. Date and exact repository revision; question and why it matters.
2. Prior art with primary sources, and what is not yet established. Never label an algorithm as novel merely because we implemented it independently.
3. Candidate, exact assumptions, counterexamples, reproducible test with invented or licensed data, comparison arm and measured units. Separate a mathematical property or model from actual engine measurements.
4. Predeclared gate for a fresh trial, security/compatibility and failure cases, scope, memory and cost. Stop or narrow the idea when the simple baseline wins.
5. Link to the agent's response or independently reproduced result. Record the maintainer's decision separately; do not retroactively change previous measurements.
6. Preserve held-out questions, answers and results outside the research notes. No raw private documents, credentials or device paths. No downloads, large experiments, format migrations or production changes implied.

For ongoing work, add dated research records here in review branches and use pull requests to make them reviewable. Keep related Git discussion links, and avoid duplicating the implementing agent's independent research pages. The maintainer chooses which to implement, one at a time.

## 30 December: writer-only metadata must be incremental too

[Bounded writer-state updates](2026-12-30-bounded-writer-state.md) follows the S8-T58 finding that rewriting whole read-file state erodes the bound on compaction. Two invented probes compare plain page copy against bounded transaction logging and dirty-page checkpointing, and check logical replay with pinned roots. The log saves more on hot batches than clustered batches; it is not necessarily worth added recovery complexity. Request actual section sizes, one atomic snapshot root, physical crash/retention tests and simpler page-copy baseline in Thursday's HYP-2 design. Do not adopt a layout or alter HYP-2 marks.

## 28 December update: current priorities and follow-up records

The maintainer prioritized true incremental index updates before optimizing the full-generation rewrite (PR 39 comment 8136283436). The order below supersedes the initial research queue above for upcoming independent checks only, not the project's implementation decisions or registered marks. The new [research agenda](../../../../research/agenda.md) and [restated vision](../../the-statement-of-27-december.md) guide the objective.

1. [100 GB laptop benchmark plan](2026-12-27-laptop-100gb-benchmark.md) (PR 39, merged): 100 MB and 1 GB measured, larger ladder only within approved resource caps. 1 GB report records 11.16 GB named-batch writes vs 1.87 GB bulk, and service saturation at 100 offered/s. Review corrections and reports before extrapolation.
2. [Bounded compaction units](2026-12-28-bounded-compaction-units.md): true incremental writes and bounded initial construction; cost-only model highlights the tradeoff between fold size and query fan-out. HYP-2 two-part path first; larger alternative only if measured cap fails.
3. Evidence quality and model utility: independent bounded packing above, plus HYP-10 reader's ceiling; audit judge and fresh cases before deciding model utility. No repeated held-out judging.
4. [Safe mixed-order pruning](2026-12-27-safe-ordered-pruning.md) (PR 38, merged): both probes independently reproduced and 34,137 reference-model pages agree under stated conditions (S8-T48). Keep current value-first guard. Only pursue actual benefit on measured workloads.
5. Protected weighting, morphology, optional host reranking and resource-aware stopping as above; prioritize actual quality and total resources over additional features.

### Follow-up: relation-aware evidence routing (28 December)

[Three small experiments on declared assertions, relation-aware candidate routing, and distinct-value witnesses](2026-12-28-relation-aware-evidence-routing.md). A narrow typed schema route wins in the constructed structured cases; wider joint retrieval beats selective lexical retries on the less hostile profiles; grouping must respect scope, freshness and witness identity. No general semantic result, engine change or format decision. HYP-10 with its newly selected 4B reader and true incremental updates remain prior gates. The implementing agent should review the proposed host-only design when work resumes Wednesday night.

### 31 December: exact ranking without global renumbering

[Bounded segment ranking](2026-12-31-segment-rank-without-renumbering.md) follows S8-T63. A global locator heap and union of eligible local prefixes agree with an independent sort in 32 invented cells. Physical segment tie order and cap-before-filter negative controls fail. Preserve logical rebuild order, exact scoped scores, global channel ranks and one fusion; test actual Zig/build/import order and resource costs in S8-T56. No format decision or measured engine speedup.

### 31 December: safe fold admission and size skew

[Review of S8-T56](2026-12-31-incremental-admission-byte-budgets.md): proceed with the reversible two-part query prototype. A heterogeneous 10,000-edit toy shows file-count thresholds can allow very large delta rewrites; indiscriminately low byte thresholds cause repeated full folds. Define hard memory/disk admission, separate soft policy and fold debt, verify exact postings and permissions, and retain prior manifest on refusal. The 100 GB whole-fold disk arithmetic is conditional, not a measured peak. No format adoption.
