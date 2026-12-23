**Result: merge with follow-ups** (as a record, like the two proposals before it; three text changes before the merge)

# Review of pull request #29: the S7-T5 evidence contract and a grounded-answer replay (8 Dec 2026)

**What was reviewed.** Commits `21f7cd43` and `faaaaea8` (branch `review/s7-t5-evidence-and-answer-replay`, head
`faaaaea8`) on `main` at `f0ff5023`: one new file,
[docs/proposals/s7-t5-evidence-and-answer-replay.md](../proposals/s7-t5-evidence-and-answer-replay.md) (153 lines).
The second commit changes one link only (the review of #27, from a path that did not resolve to `../reviews/...`).
Documents only. Read against the S7 plan, `ROLES.md`, the capability process, the task files S7-T1 to S7-T4, the
reviews of #26, #27 and #28, the requirements register, `contracts/`, `PROJECT-STATE.md` and `03-next.md`, all at
`faaaaea8` (equal to `main` outside the new file). Written by an independent reviewer agent (Opus 5.5) at the
orchestrator's request. The author is another agent; nothing here was changed in the pull request, and nothing the
proposal asks for was carried out.

"Plan" below is [`docs/plans/2026-12-06-local-context-retrieval-plan.md`](../plans/2026-12-06-local-context-retrieval-plan.md);
"proposal :N" is a line of the new file; "LCS" is [`docs/local-context-score.md`](../local-context-score.md); "TSS" is
[`docs/text-search-score.md`](../text-search-score.md).

**Why merge with follow-ups and not do not merge.** Its claims about the repository are true but for a few small
points; it changes no code, contract or fixture; and the project's habit is to merge an outside proposal unchanged
as a record and to decide what is adopted in the plan (plan :7-11, :157-161). The trouble is its framing, not its
facts. It names itself "a handoff to the S7-T5 agent" and tells that agent what to build, beyond what the plan's
S7-T5 is. Before the merge, as text only (they can be made in the merge itself):

1. **Header (proposal :3-9).** Say what it is: an outside proposal recorded for the orchestrator. Nothing in it binds
   S7-T5 until the plan or S7-T5's task file adopts it. Drop "handoff to the S7-T5 agent" and the imperative "Follow
   ...". Under `ROLES.md` :52 the orchestrator writes task files and rulings; a builder reads those (finding 2).
2. **Date (proposal :3).** "Proposed, 9 Dec 2026": both commits are dated 8 Dec 2026, 22:37, at -0500, and the
   repository dates its records in that local time (finding 11).
3. **Budget unit (proposal :35).** Name the scorer. "The existing scorer's rule" (UTF-8 bytes of passage content) is
   the 58-case scorer's (LCS :319-321). "Historical 4,096" is the 181's budget, which is on the whole envelope's
   bytes (TSS :173-174): a different unit (finding 8).

After the merge: the orchestrator folds what is new in section 1 into S7-T5's task file (list in section 3 below).
The owner decides whether a model-answer replay belongs in the project at all ("For the owner").

## What was run

| Command (from the worktree root) | Outcome |
| --- | --- |
| `git status --short`; `git log --oneline -4`; `git diff --stat f0ff5023..HEAD` | clean; 2 commits on `f0ff5023`; 1 file, +153 |
| `git diff 21f7cd43 faaaaea8` | one line: the #27 review link gains `../reviews/` |
| `python3 -I scripts/check_no_home_paths.py` | exit 0, no output |
| `python3 -I scripts/check_layers.py` | OK (49 files in layers, 85 files hold 731 tests, API 116 names in 26 namespaces) |
| `python3 -I scripts/check_requirements.py` | OK, exit 0 |
| `git grep -nP ' +$' -- '*.md'` | no match (exit 1) |
| Non-ASCII in the new file | one pair of curly quotes, :63; 15 other documents under `docs/` use them too |
| Each relative link resolved from `docs/proposals/` with `test -f` | 7 links, 6 distinct targets, all exist and are tracked |
| The external link (ALCE), fetched | the EMNLP 2023 paper "Enabling Large Language Models to Generate Text with Citations"; its abstract names automatic metrics for fluency, correctness and citation quality |
| GitHub, without signing in: the pull request, run 48222311317 and its jobs, pull request 27 | #29 open, head `faaaaea8`, base `f0ff5023`, 1 file; run `checks` (`pull_request`, head `faaaaea8`): **success**, jobs `checks`, `native-linux`, `native-linux-release`, `unicode-13-goldens` all success; #27 open, unmerged, head still `dad88b70` |

No engine build and no suite was run: only a document changed.

## 1. Every claim about this repository

| # | Proposal | Claim | Verdict | Shown by |
| --- | --- | --- | --- | --- |
| 1 | :3 | reviewed baseline `f0ff5023` | true: the pull request's base and `main`'s head | API, `git log` |
| 2 | :3 | "Proposed, 9 Dec 2026" | **ahead of its commits**: both are dated 8 Dec 22:37 -0500 | `git log --date=iso` |
| 3 | :5-7 | the S7 work order; the capability process, step 6b | true; 6b is the maintainer's approval gate | plan; `docs/capability-process.md` :123-137 |
| 4 | :16-18 | the engine retrieves, the caller's model answers; no model, tokenizer or hosted service in the Zig core | true and consistent | INV-01, INV-06 (`docs/requirements/README.md` :75, :80); plan E2 :47 |
| 5 | :20-21 | the baseline answers 17/38 tuning questions as asked on the CLI and 23/38 via tools | true. "Tools" is `searchd serve`'s tool protocol, not `searchd mcp` (finding 9). The whole gap of 6 is the not-expressible count (12 against 6); with the nearest request both answer 29/38 | LCS :250-252, :469-472 |
| 6 | :22 | close the request gap rather than score a widened request as a win | true to the scorer's rule (not expressible counts as not answered) | LCS :269-270; plan :70-71 |
| 7 | :23-24 | the FTS5 comparison shows a small edit rewrites 166.9 MB at 100,000 files while warm retrieval is fast | true: 166,922,971 B written for one changed file; a word in one file in 8.46 us in a session. First measured by S7-T3; still true after S6-T37 (generation files byte-identical) | `docs/engine-comparison-fts5.md` :220; `PROJECT-STATE.md` line 3 |
| 8 | :32 | path prefix; kind and mtime filters; missing time is unknown | `path_prefix` exists; kind and mtime are new; "unknown, not a match" is the plan's `not_filterable` | plan E3 :48; `contracts/tools/*.request.schema.json` |
| 9 | :33 | keep direct and indexed modes; opt-in `auto`; no automatic persistent index | true to the plan (S7-T5 row; "Deferred") | plan :125, :137-139 |
| 10 | :33 | direct and indexed modes agree when corpus and configuration match | **already met** for text (byte for byte, CAP-20); a regression check, not new work | TSS :223; `docs/direct-search.md` |
| 11 | :34 | navigation separate and outside the evidence budget | true to the plan (LC-01, folded into S7-T5) | plan :125 |
| 12 | :35 | count UTF-8 passage-content bytes under "the existing scorer's rule" | true of the 58-case scorer; **ambiguous**: the 181's rule counts the envelope (finding 8) | LCS :319-321; TSS :173-174 |
| 13 | :35 | 6,000 as default comparison, 4,096 historical; add 2,048 in the replay | 6,000 and 4,096 true (E2); 2,048 has no reason given (finding 8) | plan :47 |
| 14 | :35 | the engine has a budget to compare against | **no**: no byte budget exists, `top_k` is the only size control; a byte budget is a new request field, S7-T5's to propose | `docs/measured-baseline.md` :556; `contracts/tools/search_knowledge.request.schema.json` |
| 15 | :36 | host-reported coverage provenance | true to the plan (S7-T5 row, from the #28 review) | plan :125 |
| 16 | :41-42 | PDF/DOCX locators left to S7-B1 | true | plan :128; #28 review :151-156 |
| 17 | :51-52 | the 58 local-context cases and their split and reporting rules | true: 58 cases; 44 tuning and 14 held out after seven were seen; held out published as counts only | LCS :3, :357-380 |
| 18 | :52-53 | the 181-question set as the regression control | true (E1) | plan :46; TSS :56 |
| 19 | :54-55 | "use D8's fresh, separately held-out assessment" | **stated as settled**: D8 is an open question to the maintainer (finding 10) | plan :236-246 |
| 20 | :89-99 | gates "to propose for maintainer approval" | consistent with D5 and step 6b | plan :214-215 |
| 21 | :107-108 | do not use the loaded-Mac figures as SLOs | true: every S7-T3 and S7-T4 cell is labelled loaded | `docs/engine-comparison-fts5.md` :3-7 |
| 22 | :113 | relevance and semantic cache are D6 and D7 | true mapping (D6 the cache, D7 query expansion) | plan :216-235 |
| 23 | :120-121 | the #27 review shows filling top-k is not evidence of success | true: the strict pass fills all ten slots on 154 of 181 typed questions | #27 review :26-29 |
| 24 | :132 | CAP-21 document vectors remain separate | true; CAP-21 is Proposed | `docs/requirements/README.md` :109 |
| 25 | :133 | write scaling is D9 and D10 | true mapping; both open | plan :247-271 |
| 26 | PR body | "Use the existing S7 approval process" | there is no S7-specific process: it is the capability process's step 6b, which the plan's D5 applies to S7-T5 | plan :214; capability process :123 |
| 27 | PR body | "verified the six relative link targets" | true: six distinct targets (seven links; LCS twice) | section 2 |
| 28 | PR body | "No modification to #27" | true: #27 open, unmerged, head `dad88b70` as reviewed | API |
| 29 | PR body | "Keep the 58-case local-context and 181-question control fixtures unchanged" | true of this pull request: no fixture is touched | `git diff --stat` |

29 statements: 23 true, two of them with a note (5: the tools measured are `serve`'s, not `mcp`; 26: the process is
step 6b); 1 already met and asked for again (10); 1 resting on something that does not exist yet (14); 1 ambiguous
(12); 1 open question stated as settled (19); 1 date ahead (2); 1 with no reason given (2,048 in 13). None is false
in a way that would mislead a reader of numbers.

## 2. The links

From `docs/proposals/`, all resolve to tracked files: `../plans/2026-12-06-local-context-retrieval-plan.md` (:5),
`../capability-process.md` (:6), `../local-context-score.md` (:20, :51), `../engine-comparison-fts5.md` (:23),
`../text-search-score.md` (:52), `../reviews/2026-12-06-pr-27-lexical-first-expansion.md` (:120; broken in
`21f7cd43`, fixed in `faaaaea8`). None carries an anchor. "Step 6b" (:6) is named in the text with no anchor; the
heading exists (capability process :123). The external link (:86) answers and is the paper it says it is.

## 3. What it would commit the project to

**Inside the engine: nothing beyond what the plan already gives S7-T5.** Its section 1 is the plan's S7-T5 row (one
given file, `auto`, kind and time, navigation apart from evidence, one coverage vocabulary) with the LC-01 points
the #28 review folded in. Those points are navigation outside the budget, a byte budget as a request field,
host-reported coverage, and changed-during-read beside the answer (plan :125; #28 review :141-149). It says no
model, tokenizer or hosted service in the core (:16-18). It changes no default (:8). That holds to the objective: a
light local engine, the core apart from the interfaces, no model inside. The contract changes it presupposes are
additive fields on `search_knowledge` and the command line: a byte budget, an evidence/navigation split, coverage
and snapshot provenance, and `auto`'s selection and reason. They are a contract minor version and S7-T5's to draft.
They become the maintainer's to approve at 6b (D5).

**New in section 1, worth a line in S7-T5's task file** (the orchestrator's to rule):

- one authorization snapshot governs every ranking lane, passage lookup and diagnostic; an access change before the
  answer is written fails closed or reruns (:38-40);
- never join citations from two published generations in one answer (:40-41);
- the test list (:42-45): sibling-prefix boundaries, unknown mtime, filename-only lookalikes, overlapping spans, two
  facts in two sections, a budget too small for one passage, a file changed mid-read, a newly unauthorized source;
- "request expressibility" and "retrieval success" reported apart (:46-47); the scorer already has the
  not-expressible column (LCS :269), so this is a reporting rule, not new scoring.

**Outside the engine, new, and not in the plan:** an answer-generation stage driven by a model (:72-79), and gates on
its output: grounded correctness, fewer model input tokens (:93-97). That commits the project to:

- a dependency on some model, local or hosted, for the experiment. None is named. Cloud calls are excluded only from
  "default CI" (:77), so they are expected elsewhere: a network dependency and a cost with no payer named;
- an engine capability's acceptance resting on a model's behaviour and tokenizer. The plan chose bytes over tokens
  because "tokens differ by model and by script" (E2, :47). A token gate brings that back by another door;
- tooling with no stated home. "Replay-only tooling may proceed in isolation" (:144-145) does not say where (Python
  under `scripts/`, Zig under `benchmarks/`), nor that a vendor client library would be a third-party package. The
  CI step "Dependency-free relevance mechanics invariant" and INV-06 bear on that.

**Already decided otherwise, or open with a recommendation against:**

- *S7-T5's scope.* The plan's row says S7-T5 "changes the engine: documents only" and is the capability draft (plan
  :125). Building starts at S7-T6, after approval. The proposal gives S7-T5's implementer a runnable replay, a
  machine-readable paired report (:143-145) and a cost report with update tests on a device (:101-109). That is
  three tasks, against the rule that a task is one behaviour with a command and a number (`ROLES.md` :53; plan
  :151-153).
- *Who files.* "Implementer: draft/register S7-T5 and propose gates first" (:143). Under `ROLES.md` :52 the
  orchestrator writes task files and rulings; a builder implements. The proposal also leaves out the S7 reviewer
  role and gives the validator part of the reviewer's work (:149-153).
- *The rewrite-plan shadow cache* (:122-131). The plan recommends parking D6 (:216-223). The #28 review lists "a
  shadow run of the semantic cache" under "Do not act on" (:362-364), because the measured baseline found nothing for
  a cache to save on the text path (plan :282-289). A cache of "validated rewrite plans" combines D6 with #27's rewrite
  lookup (D7, "not now" until S7-T5 is approved, plan :232-235). Its cost list includes "embedding", a query
  embedding, which serves nothing before CAP-21 (plan C3 :186).
- *The alternate candidate lane* (:114-121) is LC-03's arm with its own candidate budget, that is #27's expansion.
  It is D7's measurement if the owner says yes (#28 review :192-205), not an S7-T5 extension.
- *A "host-managed adapter"* (:131) is ambiguous: if it means a managed (hosted) search or embedding service, the #28
  review dropped "managed adapters" as outside a light local engine (:358-361).
- *Write scaling* (:133-139) restates D9, D10 and the plan's deferral of a delta format. "Measure mixed reads and
  updates" asks for concurrent requests, which the harness does not run (#28 review :189-190, :369-370).

**Does it depend on #27, or reintroduce it?** It does not modify #27 (true) and no part of section 1 or 2 depends on
it. Section 3 does reintroduce #27's two ideas, the alternate lane and a rewrite table, as "extensions after the
baseline". It labels them "not dependencies" (:111), which is true. It does not say that both are open questions
with a recommendation of "not now" (D7) and "park" (D6) (finding 6).

## 4. Is the experiment sound as specified?

**What is right.** Retrieval is scored offline first, with the model stage after it (:67-79). Current order and the
candidate are compared at the same scope and cap (:58-61). Not-expressible cases count as not answered and are not
replaced by a broader request (:62-65). Contract, packing and retrieval effects are kept apart (:65-66). The design is
frozen and hashed before the run (:51-57). An answer the model knew without a cited span is not a success (:83-84).
An LLM judge is not the sole criterion (:85). Paired win/tie/loss counts are published (:97). An inconclusive
result keeps the baseline (:99). These match the plan's discipline and the #27 and #28 reviews' asks.

**What is not defined, which an implementer would have to invent:**

- **The candidate.** "Compact pack" and "compact packing" (:60, :93) are never defined. The proposal does not say
  whether the arm reorders passages, trims them, merges overlaps, drops duplicates (S6-T27's exact-copy collapse,
  D4), or cuts passages at sentence edges (and whether it can then still "cite original text", :34). Nothing in
  the repository defines it either (searched: no document uses "compact pack" or "packing" in this sense). This is
  the variable the replay exists to test (finding 1).
- **The baseline's budget.** "Run current evidence unchanged at the native budget" (:58-59): the engine has no
  byte budget (`docs/measured-baseline.md` :556). The scorers apply theirs afterwards, top 10, by two different
  rules (finding 8).
- **Whether the variable can move on the declared workload.** On the 58 cases the baseline's answered count is
  **the same at 4,096 and 6,000 bytes in every row**: 17/17, 23/23, 29/29 tuning; 8/8, 12/12 held out (LCS
  :469-472). The suite's failures are scope, kind and time that cannot be said, lookalikes, and coverage. None is
  the cap. A packing arm has nothing to win at the two budgets the plan uses; only 2,048, whose reason is not given,
  might bind. Where the cap does bind is the 181: with `content`, 91/100 typed/query are complete within 4,096
  envelope bytes against 110/118 complete (TSS :259-261). The proposal makes that set the untouched control, not
  the workload (finding 5).
- **The model stage.** No model, vendor or revision. "Settings/seed where supported" (:73-74) sets no temperature.
  "Retain repeats for stochastic providers" (:75-76) gives no count and no rule for combining repeats into one
  paired outcome. "Label unpinned results exploratory" admits an unpinnable hosted model into the comparison. The
  proposal does not say who writes the prompt and response schema, or when they are frozen relative to the first
  look at outputs (finding 3).
- **Judging.** "Factual answer correctness" needs answer keys. The 58 cases hold required spans, must-not-cite paths
  and coverage statements (plan :88-91), not answer strings, so the keys would be new and unfrozen. "Every material
  claim is supported by a valid cited span" needs a claim split, which in practice is a model or a person.
  "Blind adjudication" (:84-85) names no adjudicator. If it is a model, a model judges a model, which the proposal
  itself forbids as the sole criterion. The ALCE paper it cites (:86-87) is a fair reference for keeping answer
  correctness apart from citation quality. From the reviewer's knowledge (not checked on the page), its citation
  metrics are themselves scored by an NLI model, so citing it does not settle who judges.
- **Statistics and thresholds.** 38 tuning cases have parts; the held-out judgement is over 12 and 10 (plan :70-73).
  "Uncertainty" names no method, and the minimum material improvement and repeat protocol are left "to agree"
  (:97-99). Step 6 of the capability process needs each criterion decidable or marked `pending` (:96-117). The
  proposal does neither: it offers a direction ("maintains or improves", "shows a benefit"). "Regression on the
  designated legacy controls" (:92) designates none.
- **The held-out rule.** The held-out part is published as three counts, and a cell covering 1 or 2 cases, or
  differing from another by 1 or 2, is withheld (LCS :357-373). Adjudicating held-out answers one by one exposes
  per-case outcomes to the adjudicator, and a paired win/tie/loss table on 12 cases differs from its neighbours by
  1 or 2 more often than not. The proposal says to keep "existing split/reporting rules" (:51-52) but does not say
  how its own outputs meet them (finding 5).
- **Leakage.** The fixtures are invented, and "invented or explicitly authorized data only" (:78) is met by them.
  Sending the held-out questions to a hosted model is still a disclosure of the held-out set outside the
  repository's control. Nothing tuned in the engine sees them, but a later model could.
- **Cost.** Paid calls are possible and unbudgeted; who pays is not said.
- **Timing.** "Retriever CPU ms and warm/cold p50/p95" (:104) and "query p95 during writes" (:105-106) do not follow
  `ROLES.md`'s five-run rule with placement and behaviour controls (:34-40). They do not follow the plan's
  definition of "cold" as a new process with a warm file cache unless the maintainer runs `purge` (E10 :55). The
  harness runs one request at a time. "Label host/phone separately" (:107) presumes a phone harness that does not
  exist for this (finding 7).
- **The example negative control** (:115-119, coastal deck screws, "316"). It belongs to no fixture domain in the
  repository; it would need a new corpus, and the proposal does not say what it controls for (finding 12).

**Against `ROLES.md` and the capability process.** "Measured numbers only" is respected: the proposal states none of
its own. The five-run timing rule is not met (above). The process's decidable gate is not met but is honestly left to
approval. The new tuning mini-set (:53-54) is in the spirit of E1 (its own folder, the control untouched). It needs
its size, author and freeze stated before it is scored. The plan's owed held-out coverage number (plan :76-77, the
"fourth held-out number" carried from S7-T2) is not mentioned, though S7-T5's coverage work is to be judged on it.

**Verdict on soundness:** the retrieval half (:67-71) is sound and mostly exists already: the 58-case scorer checks
spans, must-not-cite, coverage, citation read-back (0 invalid of 1,404, LCS :651) and parity. The generation half
is not reproducible as written: no candidate, no model, no judge, no repeat count, no threshold.

## 5. Where it sits against the work in progress

The engine's last three tasks (S6-T35, S6-T36, S6-T37, all merged 8 Dec) bring a write's and an open's memory down
for the phone. `03-next.md` :304 names the next engine work as unfiled: a write's rise that still grows with the
number of files, the dictionary decoded at open, a fresh build in bounded runs. Then "the capability draft (S7-T5)
before any behaviour is built". The owner's priority of 22 Nov is text search of local files and synced folders
first, for the engine and the app that ships on it.

- **Section 1 (the contract)** is the next S7 item and on that line: it makes questions that cannot be asked today
  askable (file, kind, time) and makes coverage honest. That is where the 58's failures are. It is worth folding in
  now, as listed in section 3.
- **Section 2 (the model replay)** is premature. On the declared workload the byte cap decides no case at 4,096 or
  6,000. The candidate is undefined. A model stage adds a dependency and a cost to measure a variable that the
  existing span-based scorer measures without one. It would be worth filing only when all of these hold:
  1. S7-T5's contract is approved and the scope and filter tasks have moved the as-asked counts;
  2. a measured case set exists where the cap binds (the 181 with `content` is one; a 2,048 cell on the 58 would
     have to show it binds there);
  3. a packing arm is defined in one paragraph that a builder can implement;
  4. the owner has said whether a model may be used, local or hosted, and who pays;
  5. D8(b)'s blind held-out cases exist, if any held-out gain is to be claimed.
- **Section 3** is the owner's open questions (D6, D7, D9, D10) restated. D9 and D10 bear directly on the phone
  (a rescan on every launch rewrites the whole index) and were put to him again on 7 Dec. The cache and the
  alternate lane are recommended against for now.

So: section 1 is the next most valuable thing in S7 once the memory follow-ups allow it. Section 2 is a parallel
track that is not yet ready. Section 3 adds nothing to the questions already put to the owner.

## 6. Hygiene and the checkers

- **Checkers:** home paths, layers, requirements: all clean (table above). No trailing whitespace in any `*.md`.
- **Place:** `docs/proposals/` exists and holds two earlier outside proposals, each merged as a record and linked
  from the plan that reviewed it (plan :7, :157). No index or README lists proposals, so none needs a line. The plan
  should link this one when it records what is adopted, as it did for the other two.
- **GitHub's checks:** run 48222311317 (`checks`, event `pull_request`, head `faaaaea8`) completed with success in
  all four jobs. For a change of one Markdown file that shows the suites still pass on Linux on the merge of this
  head with `main`. It also shows that the step "No trailing whitespace in docs/scripts" passed on the new file. It
  does not check the document's content, its links, its claims or its numbers. No checker reads `docs/proposals/`
  beyond the whitespace step, the home-path check and `tests/test_privacy.py`, which read every tracked file. Step
  logs were not read.
- **Commits:** both are authored by the maintainer's account, with one-line messages ("Propose S7-T5 evidence
  contract and grounded-answer replay"; "Fix link to the independent query expansion review"). Neither carries a
  `Co-Authored-By` line, as with #27 and #28 (#28 review :245-247). No session trailer, which `ROLES.md` :10 forbids.
- **Names:** no person is named. Products and works named: SQLite FTS5 (already compared in S7-T4) and the ALCE
  paper (a public reference). The deck-screw example names no brand. No home path, machine or user name.
- **External sources:** the one cited (ALCE) is real and apt for the separation it is cited for. None is cited where
  one is needed most: model choice, the cost of a run, and a method for uncertainty on paired outcomes at n of 12
  to 38.

## Findings

1. **High — the candidate arm and the baseline's budget are undefined** (proposal :58-61, :93). "Compact pack" is
   the thing the replay tests and is never defined. "Native budget" does not exist: `top_k` is the only size
   control (`docs/measured-baseline.md` :556). An implementer would invent the experiment's subject.
2. **High — it widens S7-T5 beyond the plan and goes round the roles** (proposal :3-4, :143-153; PR body items 1-3).
   The plan's S7-T5 is a capability draft, documents only (plan :125). The proposal hands S7-T5's implementer a
   replay harness with a model stage, a paired report and a cost report with on-device update tests. It asks the
   implementer to "draft/register S7-T5", which is the orchestrator's (`ROLES.md` :52-53). As a record it is
   harmless; as the "handoff" its header calls it, it is a second task queue, the thing the #28 review asked to
   avoid (#28 review :355-356). Before-merge follow-up 1 fixes the framing.
3. **Medium — the model stage is not reproducible as written** (proposal :72-79). It names no model, revision or
   vendor, and no temperature, repeat count, combining rule, prompt author or freeze point. It allows unpinned
   hosted results as "exploratory" and names no payer. "No cloud calls in default CI" implies hosted calls elsewhere.
4. **Medium — gates on model tokens and model-answer correctness** (proposal :93-97). An engine capability's
   acceptance would rest on a particular model's tokenizer and behaviour. The plan chose byte budgets to avoid
   exactly that (E2, :47). This is the owner's decision (below).
5. **Medium — the declared workload cannot show the effect, and the held-out rules are not met** (proposal :51-57,
   :89-99). On the 58 cases, answered at 4,096 equals answered at 6,000 in every row (LCS :469-472). The binding
   case set (the 181 with `content`, TSS :259-261) is cast as the untouched control. No threshold is decidable or
   marked `pending` (capability process :96-117). Per-case adjudication of held-out answers, and paired tables on
   12 cases, run into the held-out publication rule (LCS :357-373).
6. **Medium — section 3 reintroduces two items with open recommendations against them, without saying so**
   (proposal :113-131). One is a shadow-tested rewrite-plan cache (D6 "park", plan :216-223; #28 review "Do not act
   on", :362-364). The other is #27's alternate lane (D7 "not now" until S7-T5 is approved, plan :232-235). The
   "host-managed adapter" (:131) is ambiguous against "managed adapters dropped" (#28 review :358-361).
7. **Medium — the timing and cost method does not meet `ROLES.md`** (proposal :101-109, :136). "Warm/cold
   p50/p95", query p95 during writes, and mixed reads and updates do not follow the five-run rule with controls
   (`ROLES.md` :34-40) or the plan's "cold" (E10 :55). They need a concurrent harness that does not exist. "Phone"
   figures need a harness that is not there for this.
8. **Low — two budget units under one phrase; 2,048 unexplained** (proposal :35). "The existing scorer's rule"
   counts passage content (LCS :319-321). "Historical 4,096" is the 181's envelope budget (TSS :173-174). No reason
   is given for 2,048.
9. **Low — "CLI and MCP"** (proposal :13, :146-147, PR body). The measured 17 against 23 is the command line against
   `searchd serve`'s tool protocol (LCS :250-252). `searchd mcp` answers the same tools (S3-T6) but was not the
   surface measured. The gap of 6 is exactly the not-expressible gap (12 against 6), and the nearest request answers
   29/38 on both. The disparity is in what can be asked, not in the evidence returned. The proposal half-says this
   at :46-47.
10. **Low — D8 stated as settled** (proposal :54-55). D8 is open; the plan recommends (a) now and (b) before the first
    task whose merge depends on a held-out gain (plan :236-246). The held-out coverage number owed before S7-T5's
    coverage work is judged (plan :76-77) is not mentioned.
11. **Low — the date** (proposal :3). "9 Dec 2026" against commits of 8 Dec 22:37 -0500. "Reviewed baseline
    `f0ff5023`" is right.
12. **Low — the negative-control example** (proposal :115-119). It is outside every fixture domain, needs a new
    corpus, and does not say what it controls for.
13. **Low — commit metadata** (both commits). No `Co-Authored-By` line on agent-written commits, as on #27 and #28.
    Fix at integration if the rule for agent commits is to hold.

## For the owner

1. **Does a model-answer replay belong in the project's evaluation at all?**
   - (a) No: S7-T5 stays the retrieval contract with span-based gates, as the plan says.
   - (b) Later, as a separate task: after S7-T5 is approved and a defined packing arm exists, run it as descriptive
     evidence that gates nothing.
   - (c) Now, inside S7-T5's gate.

   Recommendation: (b). The 58's existing scorer already measures what a grounded answer needs from the engine.
   The cap decides no case on it today.
2. **If a model is used: local weights pinned by digest, or a hosted model?** And may any call cost money, paid by
   whom? Recommendation: local weights only, pinned by digest, until a budget and a payer are named. Hosted models
   cannot be pinned, which makes their results exploratory by the proposal's own rule.
3. **May an engine capability's acceptance depend on model tokens or a model's answers?** Recommendation: no. Gate
   on bytes, spans, citations and coverage, which the engine controls. Report tokens beside them, labelled with the
   model.
4. **D8.** Recommendation unchanged: (a) now, and (b), blind held-out cases written fresh, before any task whose
   merge rests on a held-out gain, a packing arm included.
5. **D6 and D7, as the proposal's section 3 restates them** (a shadow rewrite-plan cache; an alternate candidate
   lane). Recommendation unchanged: park D6; D7 not before S7-T5 is approved. Neither is an S7-T5 extension.
6. **D9 and D10.** Unchanged from the plan and the #28 review: (b) and widen CAP-23. They matter more to the phone
   than anything in this proposal's section 2.

The orchestrator's, not the owner's:

- how S7-T5's task file takes section 1's new points;
- whether a 2,048 cell is reported;
- what "compact packing" would be if it is ever filed;
- where replay tooling would live;
- the budget unit's wording;
- the before-merge text changes.

### Not checked

- Whether today's code already holds one authorization snapshot across every ranking lane and diagnostic (proposal
  :38-40). Not read in the code.
- Whether the command line's whole-folder coverage counts would leak counts outside a narrower scope (relevant to
  :36's "never leak excluded paths or counts"). Not read in the code.
- How ALCE computes its citation metrics: only the abstract page was read; the NLI point is from the reviewer's
  knowledge.
- The prices of any model, and whether a local model small enough for the build machine exists with Tamil support.
- The step logs of run 48222311317 (job and step conclusions only, read without signing in).
- Pull request 27's content beyond its state and head.
- The size of passages in the 58-case folder, so whether a 2,048 cap would admit any passage on most cases.
- No engine build, suite run, timing or phone measurement: none was needed for a documents-only change.
