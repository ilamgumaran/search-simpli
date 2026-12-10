# S7-T5 companion proposal: one evidence contract and a grounded-answer replay

**Proposed, 8 Dec 2026; reviewed baseline `f0ff5023`.** This is an outside
proposal recorded for the orchestrator, not a capability approval, a task file
or a second task queue. Nothing in it binds S7-T5 until the
[S7 work order](../plans/2026-12-06-local-context-retrieval-plan.md) or S7-T5's
task file adopts it, and the [capability process](../capability-process.md),
including step 6b before any change to runtime behavior, applies to whatever is
adopted. Wire field names below are illustrative. The proposal changes no
existing default, freezes no new threshold by implication, and edits no
existing judged fixture.

*Corrected at the merge (orchestrator, 10 Dec 2026), as the
[independent review](../reviews/2026-12-08-pr-29-s7-t5-evidence-and-answer-replay.md)
set before it: this header (it addressed the S7-T5 builder), the date (the
commits are of 8 Dec), and the budget row's unit (it now names its scorer).
The rest is the author's text, unchanged; the review's findings on it stand.*

## Outcome and why this comes first

Given the same question, authorized scope and corpus snapshot, CLI and MCP
should return the same small, ordered set of **source passages that support
an answer**, with enough provenance to read them back. A filename hit helps
navigation, not factual support. The engine retrieves; the caller's model
answers, cites or abstains. No model, tokenizer or hosted service is required
by the Zig core.

The [local-context baseline](../local-context-score.md) answers 17/38 tuning
questions as asked in the CLI and 23/38 via tools. First close the request and
evidence gaps, rather than scoring a widened request as a win. The
[FTS5 comparison](../engine-comparison-fts5.md) also shows that a small edit
can rewrite 166.9 MB at 100,000 files even though warm retrieval is fast.
Measure context tokens, query CPU and writes separately; a cache that saves
tokens is not evidence it reduces index cost.

## 1. Capability draft: contract and edge cases

| Surface | Proposed behavior |
| --- | --- |
| Request | Explicit file or directory/root scope; canonical root-relative, component-aware path prefix; optional kind and inclusive mtime bounds (missing time is unknown, not a match). Resolve the caller's effective authorization first; the query and filters only narrow it. An unsupported requested restriction is an error, not permission to widen. |
| Mode | Keep explicit direct and indexed modes. Opt-in auto may reuse a compatible published snapshot or attempt bounded read-only direct search; return the selection/reason and a clear status if the work limit is reached. No automatic persistent index or global file-count cutoff. Direct and indexed modes agree when eligible corpus, analysis and configuration match. |
| Evidence | Ordered, deduplicated body passages; stable tie-breaks, source identity and exact locator, scoped to the pinned generation in indexed mode. Navigation is distinct and bounded separately, outside the evidence budget. Keep literal lookup behavior; don't treat fuzzy neighbors, path matches or metadata as support. Cite original text, not an LLM summary. |
| Budget | Count UTF-8 passage-content bytes under the rule of the 58-case local-context scorer ([local-context score](../local-context-score.md)), not characters or model tokens. Default experimental comparison at 6,000 and 4,096 bytes of passage content (4,096 is also the budget of the 181-case [text-search score](../text-search-score.md), which counts the whole envelope's bytes: a different unit); add 2,048 in the replay only. No breaking a citation at the cap. Report packing omissions independently of whether the sources were searched. Bound envelope metadata separately; record the full serialized bytes/tokens actually sent to the model. |
| Coverage and freshness | Distinguish complete no-evidence from no evidence found under incomplete coverage, and permit partial coverage even when some evidence is present. Include scope-safe dispositions for unreadable, pending/unavailable, unsupported/oversized and changed-during-read sources; never leak excluded paths or counts. Report which snapshot answered and whether ingestion coverage is known; opening the newest published manifest does not prove it includes all disk/host changes. Retain host-reported coverage provenance rather than guessing. |

Prove one authorization snapshot governs every ranking lane, passage lookup
and diagnostic. If access changes before emission, fail closed or rerun within
the new scope. Never join citations from two published generations into one
response. Use existing textual locators now; leave the PDF/DOCX locator
contract to S7-B1. Tests must cover sibling-prefix boundaries, unknown mtime,
filename-only lookalikes, repeated overlapping spans, two facts from
different sections/files, a too-small budget, file change mid-read, and an
unavailable or newly unauthorized source. Preserve typed Tamil/English and
literal controls. Report separate **request expressibility** and **retrieval
success** so formerly unaskable cases don't disappear from the denominator.

## 2. Replay: compare retrieval and model outcomes without conflating them

1. **Freeze the design.** Start from the [58 local-context cases](../local-context-score.md)
   and their existing split/reporting rules. Keep the [181-question set](../text-search-score.md)
   as the regression control. Add a separate invented tuning mini-set for query
   drift, saturation and ambiguous/multi-source answers. Use D8's fresh,
   separately held-out assessment before claiming a gain for a ranking or
   packing change; do not tune against held-out outputs, labels or per-case
   results. Commit the case and input manifest hashes and name all exclusions.
2. **Make the baseline fair.** Run current evidence unchanged at the native
   budget as a descriptive baseline; for comparisons apply the same scope
   and 2,048 / 4,096 / 6,000-byte caps to the current-order pack and to the
   compact pack at each size. Keep hard constraints and candidate input fixed
   for packing-only arms. On unsupported baseline restrictions, log
   “not expressible as asked”; do not run broader in its place for a paired
   ranking comparison. Count unsupported cases as not answered in the
   task-wide outcome. Keep new contract, packing and alternate-retrieval
   effects as separate comparisons.
3. **Score retrieval offline first.** With frozen fixtures and a fixed index
   digest, verify required supporting spans, citation read-back, forbidden
   support, coverage and parity. Record evidence order and bytes; rerun for
   the same canonical output. A mock answer provider is enough to test
   harness wiring, not answer quality.
4. **Then replay generation outside the engine.** Freeze the model ID and
   revision (or local weights digest), settings/seed where supported, prompt,
   response schema, locale and input serialization. Change only admitted
   evidence/context and its coverage envelope. Use one runner and an
   interleaved case order; retain repeats for stochastic providers and label
   unpinned results exploratory. No cloud calls in default CI. Optional
   model runs use invented or explicitly authorized data only; store public
   fixture IDs and aggregates, not private chunks, queries or answers.
5. **Separate outcomes.** Report (a) factual answer correctness, (b) whether
   every material claim is supported by a valid cited span, and (c) correct
   abstention or qualified incomplete result on negative/partial cases.
   An answer the model already knew without cited support is not a grounded
   success. Use fixture assertions and blind adjudication for ambiguous
   answers; an LLM judge is not the sole pass criterion.
   [ALCE](https://aclanthology.org/2023.emnlp-main.398/) is a reference for
   separating answer correctness and citation quality.

**Gates to propose for maintainer approval.** Hard failures: unauthorized
paths/text/counts, stale or invalid citations, budget overrun, silent
scope widening, incomplete coverage reported as complete, or regression on
the designated legacy controls. Do not reward an unsupported confident answer
on a negative case. For compact packing, promote only an arm that maintains
or improves grounded correctness versus current ordering at the same
budget and shows a benefit: fewer model input tokens at comparable
correctness, or more grounded answers without extra tokens on the declared
workload. Publish paired win/tie/loss counts and uncertainty; agree the
minimum material improvement and repeat protocol on tuning, before looking
at the final held-out result. An inconclusive result keeps the baseline.

**Reproducibility / cost report.** Record engine and fixture digests, command,
build mode, environment, device, data shape, workload mix and repetitions.
Report retrieved bytes, actual model input/output tokens, end-to-end latency,
retriever CPU ms and warm/cold p50/p95, plus peak memory. For update tests
show bytes written, time to visibility and query p95 during writes, with
write and reopen memory peaks separated. Measure idle vs mixed workload;
label host/phone separately. Do not use the loaded-Mac figures as product
SLOs. A useful result summarizes how many fully grounded answers were obtained
for the tokens and CPU used, with the absolute counts alongside it.

## 3. Extensions after the baseline, not dependencies of S7-T5

- **Relevance and semantic cache (D6/D7):** Preserve strong lexical results.
  Compare spare slots against an independently bounded alternate candidate
  lane using the same curated/caller alternatives. Example negative control:
  coastal deck screws for pressure-treated wood, excluding hidden fasteners.
  Allow both supported coated and stainless variants; don't infer an
  unstated 316 requirement. Fill the lexical list with decoys and measure
  which cited spans the alternate lane recovers. Keep this example outside
  the frozen suites. The [#27 review](../reviews/2026-12-06-pr-27-lexical-first-expansion.md)
  shows why merely filling top-k is not evidence of success.
- **Opt-in reuse:** First shadow-test a byte-bounded cache of validated
  rewrite plans, not answers or stale passages. Match in an authorized
  partition with compatible normalization/model/rule versions and preserved
  filters, IDs, dates, units and negation; on unknown/conflict, abstain.
  Rerun fresh, scoped search on every hit against the current published
  generation. Test edits, deletes, permission changes, misses and cache
  eviction. Promotion requires judged gain from alternatives, no forbidden
  support, and net savings versus generating the same rewrites with the cache
  disabled, including lookup, embedding, validation and miss overhead.
  Packed local vectors or a host-managed adapter are separate optional
  experiments; CAP-21 document vectors remain separate.
- **Write scaling (D9/D10):** Spec no-op rescans and bounded retention first.
  Searchable metadata or coverage changes aren't no-ops. Preserve open
  readers while publishing/retiring generations. Measure mixed reads and
  updates at 10k/100k on ordinary and term-heavy data and write/reopen memory
  on device; consider a bounded Zig delta only if the agreed write budget
  still fails. Require delete visibility, recovery and full-rebuild parity
  before any format change.

## Handoff and independent validation

1. Implementer: draft/register S7-T5 and propose gates first; provide a runnable
   baseline/replay command and machine-readable paired report. Replay-only
   tooling may proceed in isolation without changing shipped behavior.
2. After approval, implement one contract slice at a time with negative tests
   and identical CLI/MCP semantics for equivalent authorized inputs. Keep
   rewrite cache and write scaling out of that implementation PR.
3. Validator: independently build from exact candidate/base commits, reproduce
   the replay report, rerun the frozen controls and prove that seeded faults
   (widened scope, wrong generation, false complete coverage and budget
   overrun) fail the gate. Return commands, counts, paired resource figures
   and any unmet gate. No rollout on the strength of a smoke test alone.
