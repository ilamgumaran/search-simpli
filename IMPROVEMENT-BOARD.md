# Improvement board

A shared, living backlog for Search Simpli that **both humans and AI agents**
work from. This is the "using and building" half of the project's Harmonized
Intelligence Orchestration (HIO) idea: the same board that a person scans to
decide what to do next is the board an agent reads to pick up a well-scoped
task, do it, and record the outcome.

> **New here?** Start at [`docs/journey/`](docs/journey/README.md) — the vision,
> how we work, the live next-task queue, and how the project evolved. Then
> [`PROJECT-STATE.md`](PROJECT-STATE.md) for exactly where it stands and
> [`docs/learning-loop.md`](docs/learning-loop.md) for the adaptive-learning
> vision that most of the top items serve. This board is the full *what next*
> with a why and an exit check per item.

The [2026-10 quality review](docs/search-quality-plan-2026-10.md) gives the
evidence, designs and [SQ task split](docs/tasks/search-quality-follow-ups.md)
for E-02, L-04, E-01/E-01A, F-01, F-02, S-01 and F-03. SQ-01's design is now
claimed/reviewed under E-02 below; implementation tasks remain unclaimed. The
plan grants no pending capability or scheduling approval.

## Directory search — owner-requested audit and design

### DS-00 — Verify content search and specify filename retrieval

- **Why:** Humans remember filenames and agents need cited body passages; current retrieval indexes only body text.
- **What:** Reproducible native/Python directory diagnostic, accurate format/phrase documentation and proposed CAP-16/FR-16 with staged DS tasks.
- **Exit check:** Current body/citation/refresh probe and baseline suites pass; filename misses retained, design independently reviewed and published without a runtime capability claim.
- **HIO tie:** Use-side human recall connected to agent evidence retrieval.
- **Owner-type:** either.
- **Status:** done (audit/design only): 27-process directory probe, full baseline suites and independent review recorded; filename implementation unclaimed.
- **Owner:** cloud Codex orchestrator; central [claim #15](https://github.com/ilamgumaran/search-simpli/issues/15).
- **Links:** [Audit/tasks](docs/tasks/directory-search.md), [CAP-16](docs/requirements/cap-16-directory-filename-search.md), [UC-006](docs/use-cases/uc-006-directory-filename-search.md).

DS-01 freezes formats/fixtures and obtains final named maintainer approval;
DS-02–DS-05 implement and verify only afterward. Existing approval, owner-review
and native-platform requirements remain separate.

## Local context retrieval — outcome and follow-up TODOs

The [outcome and acceptance review](docs/reviews/2026-12-07-search-outcomes-and-todos.md)
expands these proposed, unclaimed items. They cross-reference existing S7 work and maintainer
decisions; they are not new claims or approval to change runtime behavior.

| TODO | Why and what | Exit check |
| --- | --- | --- |
| [LC-01: Evidence and mode contract](docs/reviews/2026-12-07-search-outcomes-and-todos.md#lc-01-finalize-the-evidence-and-mode-contract-s7-t5-and-s7-b1) | Give agents verifiable passages, not filename matches treated as proof. Specify mode, scope, coverage, freshness and typed locations in S7-T5/B1. | Citation read-back, direct/indexed parity, distinct incomplete and negative outcomes, existing relevance controls unchanged. |
| [LC-02: Lower routine update cost](docs/reviews/2026-12-07-search-outcomes-and-todos.md#lc-02-spend-less-disk-on-routine-updates-d9d10-then-s7-t4) | Avoid full rewrites on no-op scans, bound retained generations, and measure a fair FTS5 comparison before considering a delta index. | No-op preserves published bytes; edits match full rebuild; bounded storage and a write/memory target for any delta prototype. |
| [LC-03: Rewrite recall with a full result list](docs/reviews/2026-12-07-search-outcomes-and-todos.md#lc-03-measure-query-rewrites-before-choosing-how-to-serve-them-d7) | Test whether bounded alternate candidates recover passages even when weaker lexical hits fill top-k. | Report judged evidence, protected constraints, negative controls and latency against current evidence; no default behavior change. |
| [LC-04: Optional semantic components](docs/reviews/2026-12-07-search-outcomes-and-todos.md#lc-04-keep-optional-vectors-managed-search-and-caching-distinct-d6d7-cap-21) | Measure compact rewrite lookup separately from document vectors and evidence caching; leave managed search optional. | Compare incremental recall, float/int8 disagreement and memory vs caller alternatives; retain explicit opt-in and keep caching in shadow. |

## How to use this board

This board is meant to be **edited by whoever advances it** — a maintainer, a
contributor, or an agent given the repo. The rules keep it trustworthy as many
hands touch it.

1. **Every item states its *why*.** No item is just a task. It names the value,
   who it serves (human user, agent user, or contributor), and how we will know
   it worked. If you cannot state the why and the exit check, it is not ready
   for the board — put it under *Ideas needing shaping*.
2. **Claim before you build — make the claim centrally visible first.** A local
   branch and an open PR do **not** serialize the board: two contributors can each
   branch from `main`, mark the same item in-progress locally, and start building
   before either claim is visible. So the claim must land somewhere atomic and
   shared *before* substantive work begins — the canonical mechanism is a GitHub
   **issue** assigned to you and referenced from the item (or, if issues are off, a
   tiny claim-only PR that just sets `Status: in-progress` + `Owner` and is merged
   fast). Only then create a feature branch from `main`
   (e.g. `git checkout -b <short-item-name> main`) and open the working PR. If a
   `CONTRIBUTING.md` is added later, follow it instead.
3. **If the item is a new capability, run the capability process.** An item that
   introduces new observable behavior, a new requirement, or a new contract is a
   *capability*, not a tweak: follow [`docs/capability-process.md`](docs/capability-process.md)
   so its use case and requirements land in the
   [requirements register](docs/requirements/README.md) and its conflicts are
   checked before you build. Small invariant-preserving changes skip this.
4. **Land with evidence, then record it.** Follow the existing project
   discipline: append an entry to [`EXPERIMENTS.md`](EXPERIMENTS.md) (hypothesis,
   setup, observation, what worked, what failed, limits, conclusion) and update
   [`PROJECT-STATE.md`](PROJECT-STATE.md). Then set the item `Status: done` here
   with a one-line result and a link. **Never** mark an item done because code
   runs — done means the exit check was met with evidence.
5. **Improve the board itself.** Sharpen a why, split an item that is too big,
   add an exit check, correct a wrong assumption, or add a new item using the
   template. That is welcome and expected — this document is a work product, not
   a fixed spec.
6. **Respect the invariants.** Nothing here may erase the retrieval-vs-generation
   boundary, ship a change that regresses the frozen judged corpus, remove
   citations/provenance, or let learning become a source of truth. If an item
   seems to require breaking one of these, stop and raise it, do not proceed. The
   canonical list of invariants (INV-01…INV-11) lives in the
   [requirements register](docs/requirements/README.md#invariants-inv).

### Status legend

| Status | Meaning |
|---|---|
| `proposed` | Shaped, has a why and an exit check, not started |
| `accepted` | Agreed as next-up; ready to claim |
| `in-progress` | Someone (named in Owner) is actively building it |
| `blocked` | A named decision or dependency prevents progress |
| `done` | Exit check met **with recorded evidence**; linked |

### Owner-type

Who is well-suited to lead an item. Most are `either`; a few genuinely need a
human's taste or decision (`human`), and a few are mechanical enough to hand
fully to an agent (`agent`).

### Item template

```
### <ID> — <short title>
- **Why:** <the value; who it serves; what breaks or stays weak without it>
- **What:** <the concrete change, scoped>
- **Exit check:** <the evidence that proves it worked>
- **HIO tie:** <build-side / use-side, and which intelligence it strengthens>
- **Owner-type:** human | agent | either
- **Status:** proposed | accepted | in-progress | blocked | done
- **Owner:** <handle/agent, or empty>
- **Links:** <experiment entry, PR, doc, judgment fixture>
```

---

## A. Learning loop — search that improves from use

The heart of the current direction. Full design in
[`docs/learning-loop.md`](docs/learning-loop.md). Build these roughly in order;
each earns the next with evidence.

### L-01 — Interaction ledger (capture, don't yet act)
- **Why:** User/agent behavior (which passage was read, which answer was cited,
  which query got rephrased) is the richest and cheapest relevance signal there
  is, and today it is discarded. Without capturing it, no learning is possible.
- **What:** A principal-scoped ledger recording each search's full **impression**
  (every candidate shown, its position, the logging policy id, and the selection
  propensity — required for later inverse-propensity correction, not just
  clicks), subsequent `read_chunk` calls, the chunk an answering model cited,
  explicit ratings, and quick re-queries. It changes no result yet. Ships with a
  privacy/deletion lifecycle: opt-in, data minimization (unkeyed query hashes are
  not a privacy control — use redaction or a keyed rotatable HMAC), retention
  limits, deletion/export, encryption, and authorization-change behavior (see the
  doc).
- **Exit check:** A session reconstructs faithfully from the ledger; no entry
  ever crosses an authorization boundary; opt-in/retention/deletion are honored
  and a deletion request provably removes data (including derived copies);
  overhead is negligible.
- **HIO tie:** Build-side. Creates the shared memory both intelligences will edit.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** docs/learning-loop.md (Stage 1)

### L-02 — AI-assisted judgment loop (derive, human confirms)
- **Why:** The project's #1 blocker (E005B) is the lack of a real judged corpus;
  building one by hand is slow. Let the AI propose relevance labels from behavior
  and let a human confirm/correct — scarce human judgment applied only where it
  matters. Turns the corpus chore into a fast partnership.
- **What:** Tooling that proposes candidate relevance labels (from L-01 signal
  and top candidates) and presents them for one-tap human confirm/correct;
  confirmed labels fold into the **feedback/training** set, kept separate from
  the frozen holdout gate (three versioned datasets; see the doc).
- **Exit check:** Derived-then-confirmed judgments measurably grow the training
  set without contradicting existing hand-authored judgments and without touching
  the holdout gate; time-per-query drops materially vs. manual authoring.
- **HIO tie:** Use-side + build-side. Inorganic proposes, organic decides.
- **Owner-type:** either (human owns the confirming taste)
- **Status:** proposed
- **Owner:**
- **Links:** docs/learning-loop.md (Stage 2), PROJECT-STATE.md "best next step"

### L-03 — Per-context adaptive ranking (behavior changes results)
- **Why:** "Relevant" is personal and drifts. Once we can measure safely, tune
  inspectable knobs (fusion weights, lexical/semantic routing, per-principal
  preferences) so results get better for *this* user/agent — the payoff of the
  whole loop.
- **What:** Learn fusion weights / routing from accumulated signal, with
  position-bias correction, gated so no change ships that shows a measured
  regression on the versioned holdout gate beyond defined per-query/per-segment
  thresholds, then rolled out as a monitored canary. Every adaptation is
  explainable and reversible.
- **Exit check:** On the held-out gate the adapted ranker shows no measured
  per-query or per-segment regression within tolerance and improves the target
  context; the adaptation can be explained in one sentence and switched off.
- **HIO tie:** Use-side. Inorganic optimization steered by organic behavior.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** docs/learning-loop.md (Stage 3)

### L-04 — Regression gate as an automatic ratchet
- **Why:** Learning is only safe if a change that makes relevance worse is caught
  before it ships. The versioned holdout gate must act like a test suite —
  acknowledging that a finite gate bounds risk within thresholds rather than
  proving perfection, which is why per-segment checks and canary/rollback back it.
- **What:** A gate that evaluates any candidate ranking change (learned or coded)
  against the versioned holdout set — reporting per-query and per-segment deltas
  with a statistical tolerance, not just an aggregate — and blocks deployment on
  regression beyond threshold, wired so agents and humans get the same pass/fail
  signal, with a canary/rollback path for what passes offline.
- **Exit check:** A deliberately bad weight change is caught and rejected by the
  gate without human intervention, including one that improves the mean while
  regressing a single segment.
- **HIO tie:** Build-side. The shared, trustworthy referee both sides submit to.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** docs/learning-loop.md (guardrails), docs/roadmap.md (Phase 4 discipline)

### L-05 — Shared learning across a cognitive unit (org scale)
- **Why:** A team's search should improve collectively, not just per-person —
  the "home → medium org → large" progression is really a single-mind →
  many-minds progression.
- **What:** Aggregate appropriately-shared signal across members/agents, bounded
  by the collaborative-knowledge model (O-01) so private behavior never leaks.
- **Exit check:** Aggregate learning helps the group on judged multi-principal
  cases without crossing any authorization/privacy boundary.
- **HIO tie:** Use-side. Harmonizing many organic + inorganic actors.
- **Owner-type:** either
- **Status:** blocked
- **Owner:**
- **Links:** docs/learning-loop.md (Stage 4), item O-01

## B. The seam — where human and AI meet (use-side HIO)

### S-01 — Trust-calibration signal in the evidence pack
- **Why:** Defends the source-of-truth invariant for real users. The system
  should tell the human *when to trust vs. verify* — a confident wrong answer is
  the worst failure mode for at-home search.
- **What:** Make coverage/confidence a first-class field of the evidence
  response (not just a prompt instruction to "acknowledge insufficient support").
- **Exit check:** On unanswerable/negative judged queries, the signal correctly
  flags low support; measured, not asserted.
- **HIO tie:** Use-side. The handshake that keeps organic authority over truth.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** docs/architecture.md (LLM interface), item E-02

### S-02 — Plain-language "why this ranked" for end users
- **Why:** HIO win–win–win means the human grows. Surfacing *why* a result ranked
  ("matched the exact phrase" vs. "about the same thing in other words") teaches
  a non-expert to ask better questions.
- **What:** A human-readable rendering of the existing component-rank trace,
  exposed at the tool/CLI surface.
- **Exit check:** A non-expert can read why the top result won and use it to
  reformulate; verified with a couple of real users or a proxy.
- **HIO tie:** Use-side. AI teaches, human grows.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** docs/architecture.md ("explain why a result ranked")

## C. Interfaces — make it real for agents and people

### I-01 — MCP adapter over the existing tool contract
- **Why:** MCP is the standard way agents consume tools. The four operations
  (`search_knowledge`, `read_chunk`, `list_sources`, `index_status`) are already
  specified and served over JSON-RPC — wrapping them as MCP makes the whole
  "search as an LLM tool" thesis usable by real agents at near-zero design risk.
- **What:** An MCP-compatible adapter exposing the existing read-only tool
  surface, preserving authorization and the text-only (no caller vectors)
  boundary.
- **Exit check:** A real MCP client performs search/read/list/status against a
  published snapshot with authorization enforced.
- **HIO tie:** Use-side. Lets inorganic agents actually use the system.
- **Owner-type:** either
- **Status:** done (2026-10-31, S3-T6): `searchd mcp` serves the four tools (`--baseline`) and CAP-19's read tools over MCP stdio, revision `2025-11-25`; a standard-library MCP client runs search/read/list/status against a published snapshot with the principal from the command line and forged labels/vectors refused; results equal the JSON-RPC ones for every fixture judgment; overhead measured in the task's Report. A real agent over a judged snapshot (CAP-13 *Validated*) is still open.
- **Owner:** Xcode Mac orchestrator (S3 series)
- **Links:** [MCP server](docs/mcp-server.md), [S3-T6](docs/tasks/S3-T6.md), [CAP-13](docs/requirements/cap-13-mcp-adapter.md), docs/tool-protocol.md, contracts/tools/

## D. Evaluation integrity — the ground truth everything rests on

### E-01 — Representative user-derived judged corpus (E005B)
- **Why:** Current relevance evidence comes from authored fixtures and sampled
  public WANDS profiles, not a representative user folder. No production
  relevance claim is honest until a real, held-out corpus exists. This
  is the project's own stated best next step and gates L-03, S-01, and routing.
- **What:** A representative user folder, 50–100 real queries with expected
  supporting passages, split into tuning and held-out; compare BM25 / PPMI / BGE
  / fusion; save machine-readable judgments and metrics.
- **Exit check:** Held-out metrics recorded for every mode; the diagnostic neural
  gain either survives real use or is shown not to.
- **HIO tie:** Build-side. The shared ground truth for all future work.
- **Owner-type:** human (needs real corpus + judgment)
- **Status:** in-progress (tooling/specification only; human corpus and judgments pending)
- **Owner:** `ilamgumaran` + implementing agent
- **Links:** [issue #4](https://github.com/ilamgumaran/search-simpli/issues/4),
  [E-01A proposed change record](docs/requirements/cap-11-e01a-judgment-packs.md),
  docs/roadmap.md (Phase 1), PROJECT-STATE.md "best next step"

### E-02 — Negative / unanswerable evaluation
- **Why:** Current judged sets test "did it find the right thing," not "did it
  correctly refuse when nothing supports an answer." Refusal is the empirical
  guardrail for the source-of-truth invariant.
- **What:** SQ-01 specifies explicit negative/unjudged labels, separate retrieval
  and diagnostic decision metrics, and trusted visibility contexts. SQ-02 would
  implement approved mechanics; calibrated production support remains CAP-14.
- **Exit check:** The system's refusal behavior is measured, not assumed, and
  tracked over time.
- **HIO tie:** Use-side. Keeps the AI honest about its limits.
- **Owner-type:** either
- **Status:** blocked (SQ-01 design reviewed; SQ-02 unclaimed, pending step-6b approval)
- **Owner:** `ilamgumaran` + Codex orchestrator (design)
- **Links:** [claim #13](https://github.com/ilamgumaran/search-simpli/issues/13),
  [SQ-01 / E-02 design](docs/requirements/cap-11-e02-negative-evaluation.md), item S-01

## E. Organization scale — from one mind to many

### O-01 — Collaborative knowledge model
- **Why:** The jump from personal to team search is a cognitive-unit jump, not
  just a capacity jump. Needs a model of whose knowledge is whose, who vouches
  for it, and what search does when two members' documents disagree (today:
  nothing — it silently flattens conflict).
- **What:** A design note (before code) covering shared/personal/team knowledge,
  contribution/trust between members, and surfacing rather than hiding
  disagreement; builds on the existing all-required-label authorization.
- **Exit check:** A written model with acceptance criteria and at least one
  judged multi-principal conflict case.
- **HIO tie:** Use-side + build-side. Harmonizing many organic actors + agents.
- **Owner-type:** human (product/organizational judgment)
- **Status:** proposed
- **Owner:**
- **Links:** docs/authorization.md, docs/use-cases/uc-003-authorized-team-knowledge.md

### O-02 — Authenticated identity adapter
- **Why:** The caller principal is trusted configuration today. Real multi-user
  and org use needs authenticated identity feeding the same pre-retrieval filter.
- **What:** An identity/token adapter that derives the trusted principal from
  authenticated context, never from an LLM-controlled parameter.
- **Exit check:** Authenticated identity drives authorization end-to-end;
  forgery attempts are rejected, proven by tests.
- **HIO tie:** Build-side. Trust boundary for shared use.
- **Owner-type:** either
- **Status:** blocked
- **Owner:**
- **Links:** docs/authorization.md, PROJECT-STATE.md

## F. Engine and scale — only measured bottlenecks

### F-01 — Query routing to fix the equal-RRF regression
- **Why:** The 20-query diagnostic showed equal-weight hybrid (0.85) *under*
  pure BGE vector (0.90). Blind uniform fusion is wrong for some queries. Light
  routing (identifier lookup → lean lexical; concept/paraphrase → lean semantic)
  likely recovers it, is cheap, and stays inspectable — no heavy reranker needed.
- **What:** A query-feature router that adjusts channel weighting, evaluated
  against E-01's judged corpus and gated by L-04.
- **Exit check:** Routing beats equal RRF on held-out queries with no exact-match
  regression.
- **HIO tie:** Use-side. Inorganic optimization, kept transparent.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** README.md (measured status), items E-01, L-04

### F-02 — Persisted 384-d startup, memory, and concurrency benchmark
- **Why:** Current Zig scale evidence is synthetic, 32-dimensional, and
  single-query. This measurement decides whether the next engine work is ANN,
  lexical pruning, or just process/service management — the project refuses to
  add scale machinery without it.
- **What:** A benchmark covering snapshot bytes, open/startup time, resident
  memory, and concurrent long-lived 384-d queries.
- **Exit check:** Machine-readable results recorded with methodology and limits;
  the next engine decision is grounded in them.
- **HIO tie:** Build-side. Evidence before complexity.
- **Owner-type:** either
- **Status:** proposed
- **Owner:**
- **Links:** docs/scale-benchmark.md, docs/roadmap.md (Phase 2/4)

### F-03 — Full Unicode casefold parity and explicit analyzer migration
- **Why:** Python uses full casefold while the native analyzer uses simple
  one-codepoint mappings. German sharp-s, ligatures and dotted-I variants can
  retrieve differently across paths; the limitation is already documented.
- **What:** Pin a Unicode contract and measure whole-token parity first; obtain
  an analyzer-identity/migration ruling, then implement only the approved change
  through indexing, import, query and incremental reuse. Do not silently change
  old snapshots under the same identity.
- **Exit check:** Pinned parity cases and affected language judgments pass,
  predecessor fails the new regression, legacy snapshots follow the explicit
  compatibility ruling, and matching native artifacts are verified. State the
  judged-language limits; parity alone is not a general relevance claim.
- **HIO tie:** Use-side + build-side. Consistent multilingual retrieval with an
  inspectable, reversible publication contract.
- **Owner-type:** either (maintainer owns the identity/migration decision)
- **Status:** proposed
- **Owner:**
- **Links:** [design](docs/search-quality-plan-2026-10.md),
  [SQ-07 / SQ-08](docs/tasks/search-quality-follow-ups.md),
  [native analyzer limitation](zig/src/core/analyzer_v2.zig),
  [Python/Zig bridge](docs/python-zig-bridge.md)

---

## G. Publication reliability — preserve local work

### R-01 — Recover around occupied generation symlinks (S1-T23, from PR #11)
- **Why:** A dangling generation filename is occupied even though its target is absent. Automatic local indexing can pick that unusable slot and fail instead of publishing to the next free generation.
- **What:** Probe candidate entries without following symlinks; preserve existing links/snapshots and current numbering/publication contracts.
- **Exit check:** Predecessor fails the new recovery regressions; fixed engine/CLI/ABI paths choose a free generation without modifying links/data; native/Python checks pass with matching libraries (no rebuild needed: the fix has been in the natives since S4-T3 and S1-T23 changes no digest-covered file) and recorded limits.
- **HIO tie:** Reliable local indexing keeps human and agent evidence stores recoverable without destructive repair.
- **Owner-type:** agent
- **Status:** done
- **Owner:** Codex cloud session (19 Oct, filed on the branch as S1-T21; Sol implemented, parent reviewed); re-landed on current `main` by S1-T23 (Xcode Mac, 9 Nov): verified and merged 9 Nov ([Verdict](docs/tasks/S1-T23.md)).
- **Links:** [Claim issue #10](https://github.com/ilamgumaran/search-simpli/issues/10), [S1-T23 scope/evidence](docs/tasks/S1-T23.md), [PR #11](https://github.com/ilamgumaran/search-simpli/pull/11).

---

## Ideas needing shaping

Half-formed ideas live here until they have a why and an exit check. Promote to
a lettered section when shaped; delete if rejected (and say why in a commit).

- Feedback ledger surfaced back to the *user* ("this answer helped / didn't")
  as a lightweight, always-available control — relationship to L-01 to be worked out.
- Structure-aware chunking for code (UC-002) so chunks follow function/class
  boundaries rather than fixed line windows.
- Cross-encoder or LLM reranker over a small candidate set — only if routing
  (F-01) proves insufficient, and only if it preserves provenance.

## Change log for this board

Keep this short; it is a pointer to where the real record lives.

- 2026-10-31 — I-01 done by S3-T6 (the MCP server, `searchd mcp`); evidence in
  [S3-T6](docs/tasks/S3-T6.md) and [EXPERIMENTS.md](EXPERIMENTS.md).

- 2026-10-19 — Read-only quality audit and staged designs for existing work;
  shaped F-03 Unicode parity/migration, corrected E-01's evidence summary, and
  linked the [SQ tasks](docs/tasks/search-quality-follow-ups.md). No task built
  or marked done, no new measured result, existing approval gates preserved.

- 2026-07-12 — Board created. Seeded from the HIO review: learning loop (A), the
  human–AI seam (B), interfaces (C), evaluation integrity (D), organization
  scale (E), and measured engine work (F). See `docs/learning-loop.md`.
