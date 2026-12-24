**Answered.** State at 24 Dec 2026: R1 to R8 and the three found on the way each have a mend, a marked working assumption or an open question, on the branch of [S8-T10](../../tasks/S8-T10.md); nothing here is approved. The ten proposals are neither adopted nor refused. A third reading followed and is [answered too](2026-12-24-durable-evolution-contract-answered.md).

# The research-led design extensions answered, number by number

**What this is.** The authors' answer to [the second outside reading](2026-12-24-research-design-extension.md) of 24 December 2026 (pull request 34: ten proposals, and eight findings R1 to R8 on the corrected texts). [Governance](../governance.md#5-how-to-dispute-or-propose) says a review is never edited afterwards. This file is the answer. The review is unchanged.

**Who.** Rulings: the orchestrator. Verification of each finding by running or reading: Claude Opus 5.6, [here](../../reviews/2026-12-24-pr-34-research-design-extension-verified.md). Mends: Claude Sonnet 5.6. All are one vendor's models and the reviewed texts were written by the same, so our agreement with ourselves counts for little. What counts is what was run.

**The verdict on the eight.** All eight hold. The verifier would lower the weight of four (R2, R5, R6, R8). It found three more things on the way. No expected value of an older vector changed with the mends.

## The findings

"Corrected" means the text, and where there is one the reference model and vectors, now say it. A "working assumption" is written into the text as one, with the question that would change it.

| Id | Verified | What is done | Where | State |
| --- | --- | --- | --- | --- |
| R1, a stale child without a hit | Confirmed, and wider than stated | With `max_age`, `oldest` meets `fresh` as every row does. A child that fails it falls alone | [Part 6](../spec/06-answer.md), list B; SPEC-ANSWER-20; V-CHILD-019 to V-CHILD-022 | **Corrected** for `max_age`. The half for `at_least` is **open** ([VQ-310](../open-questions.md)); a child that says a false `oldest` is not found |
| R2, a cursor of another set | Confirmed | The cursor of a set carries `set_digest`, a digest of its sorted names and `per_index`, compared before `moved`; a greatest length of the text is checked before it is decoded. The digest is fixed to the byte (roots sorted and each once, 64 hexadecimal signs), and the 262,144 bytes are counted without it. VT-SET-07 has a pass mark for page two of another set | [Several indexes](../design/several-indexes.md#pages), "Pages" and "The calls"; VT-SET-07, VT-SET-10 | **Working assumption** ([VD-90](../decisions.md)). Nothing is built |
| R3, a copy of a piece that was cut | Confirmed, and a second hole | After a cut a copy stays only with the lines that repeat the piece; else it is left out and counted under `by_budget`, without setting `best_left_out_rank`. The test compares with the text the index was made from | [Evidence](../design/evidence.md#what-also_in-holds), "The packing" and "What `also_in` holds"; VT-EVID-04 | **Corrected**. Whether a copy that would have fitted shall stand for a pick that cannot be given is **open** ([VQ-328](../open-questions.md)) |
| R4, a score its own counts do not give | Confirmed | No score of words is above the plan's bound; a hit that falls leaves a list that is not `exact`, the flag says `yes`, the reason is `score_refused` | SPEC-ANSWER-07, 09, 15, list B; `answer.schema.json`; V-CHILD-028 to V-CHILD-032 | **Working assumption** ([VQ-325](../open-questions.md), which now names two more things to settle for an emptied list). Who must recompute is not ruled and stays with [VD-06](../decisions.md): V-CHILD-029 and 032 hold for every receiver, 028, 030 and 031 show one that recomputes |
| R5, an answer to another question | Confirmed, as the gap the review calls it | The `id` is the question's and the sender the child asked; a second copy asked in place of the first is not a second child, and one answer of the two is taken | Part 6, list B; SPEC-MERGE-08; V-CHILD-026, 027; VT-NET-05 | **Corrected**. The model checks the `id`; who sent an answer it cannot see. The hedge has no vector |
| R6, numbers a parser rounds | Confirmed | The value of a number is the binary64 number nearest to what is written, ties to even | SPEC-MSG-05; V-CAN-009 to V-CAN-012 | **Corrected** |
| R7, a child with another merge class | Confirmed | A list is of the class that was asked for, in this version `score`; a child with another falls alone | Part 6, list B; V-CHILD-023 to V-CHILD-025 | **Corrected**. A question that names the classes it takes stays with [VD-03 and VD-06](../decisions.md) |
| R8, the word that stood in the title | Confirmed | The evidence holds what made this passage's score and does not prove that the document passes `must` or the filters | SPEC-ANSWER-07; V-TREE-015 | **Corrected**. Whether a member shall prove it is **open** ([VQ-327](../open-questions.md)) |
| Found on the way: copies of a left-out pick vanish | By running | A pick that is left out takes its copies into the same count | [Evidence](../design/evidence.md#the-packing-in-rules-that-have-one-reading), "The packing" | **Corrected** |
| Found on the way: a score above what the plan can give is accepted | By running | As R4: the hit falls | Part 6, list B; V-CHILD-029 | **Corrected**; what the list then says is the working assumption of R4 |
| Found on the way: page two after an update is refused where `moved` is promised | By running | The page says what happens today and the two ways out | [Several indexes](../design/several-indexes.md#pages), "Pages" | **Open** ([VQ-326](../open-questions.md)) |

Also seen: the design's record allowed an `id` of 128 characters and the schemas allow 64. The [design](../design/instance-among-others.md) now says 64.

## The ten proposals

None is adopted and none refused; no text changed for any of them. The review's cited sources were opened by nobody here: what they show is the review's word.

| Proposal | What the vision already says | What is new | Goes to | Meets a ruling or a rule |
| --- | --- | --- | --- | --- |
| §2 Inventory and coverage | [Evidence](../design/evidence.md#what-complete-means): what "complete" means, the states of files, `known_from`; with a host that names the files, `complete` speaks of what the host named | A sealed view with an epoch; the state of a walk that broke off; a ledger with extractor and readable ranges | VQ-321, VD-04; step C1 | None |
| §3 Provenance of PDF, office, scans | [Use cases](../use-cases.md#3-llm-applications): text out of PDF and office files is the host's work. VQ-107 asks how a place without lines is given. S7-B1 of the [plan of 6 December](../../plans/2026-12-06-local-context-retrieval-plan.md) is the draft for typed places | The kinds of place, their units and faults; limits of a parser; headers of a table with rows | VQ-107, VQ-121; S7-B1 | A table split by rows stands against "Tables, kept whole as one passage", which is a wish there and no rule |
| §4 Protected intent, alternates | `need: must` in a plan's groups; [evidence](../design/evidence.md), step 4; a reranker runs at the host | One contract for what may not be changed; a fixed depth for alternates; protected hits | VQ-101, VQ-302, VD-14, VD-60 | **Query expansion was ruled "not now" on 23 December** (D7 of the plan of 6 December). A second list of words in one answer breaks SPEC-ANSWER-19: each channel has at most one list. As a second question it does not |
| §5 Packing by goals | [Evidence](../design/evidence.md#the-call), steps 5 to 7, `for`, `left_out`; several questions in one call; the host counts tokens | A scope and a state for each goal; a second policy to compare | VQ-204, VD-54, VD-83, VD-99; step C3 | None as an experiment beside the present order. The same page refused filling as a knapsack and rules for diversity |
| §6 Semantic cache, vectors | The cache of lists ([memory](../design/memory-and-handle.md)); step C4 and [CAP-21](../../requirements/cap-21-host-supplied-vectors.md); `approximate` in SPEC-ANSWER-09 | The five stages; vectors of questions; a table of what each provider can do | VD-58, VD-60, VD-81, VQ-118; INV-01 | **The semantic evidence cache was ruled "parked" on 23 December** (D6 of the same plan). That a cache is off by default agrees with it |
| §7 Budgets and profiles | [Memory](../design/memory-and-handle.md): `kept_bytes`, `question_bytes`, `ss_trim`; `time_ms` as the time left (SPEC-MSG-14). The default keeps tables without limit | Three named profiles; one deadline over all stages; five outcomes kept apart | VD-61, VD-85; step B3 | Admission for the whole process goes against "The engine adds up nothing over handles", chosen there, and one cache for the process was refused |
| §8 Views, revocation, buffer | Kept generations ([store](../design/store.md)), segments ([small writes](../design/small-writes.md)), `pending` in SPEC-RIGHTS-14, rights that end within minutes (SPEC-RIGHTS-06) | A view as a lease with an end; the difference between visible and durable; a fence at delivery; a log of changes | VD-08, VD-86, VD-90, VD-92, VQ-108; F-110 | **If made the general rule:** "reject further pages" stands against SPEC-MERGE-10, which labels the page `moved` ([why](../distributed-search.md#13-pages)). Holding back an answer after a revocation is stricter than VD-92, by which an erasure does not end a running question. A signed cursor is not the open JSON of "Pages" |
| §9 Commerce by variant | One value for each name (VQ-113), so a record for each variant keeps them together; a facet says `documents` or `groups`, and `adds_up` (SPEC-PLAN-19) | It is said outright, with the example and the choice of a representative | VQ-113, VQ-119, VD-55, VD-57; step D5 | None in the specification. The design's own example has `"size"` with `many: true` ([commerce](../design/commerce.md)) |
| §10 Many instances | VQ-310 (a state for each partition), VQ-311 (several bounded questions), SPEC-MERGE-18 | The digest of the assignment; one deadline and budget of bytes over the cells | VQ-310, VQ-311, VD-94, VD-03, VD-06; F-111, F-112 | **A departure of order:** managed cells first, while [gap and roadmap](../gap-and-roadmap.md) has the circle (phase 6) before managed devices (phase 7). VD-09 fixes only "then the network" |
| §11 Evidence and test matrix | The [test plan](../test-plan/README.md); VD-10 asks for a second implementation; results reported in groups (VD-99) | Cost for each request with all stages; the authors' own models brought into the repository | VD-10, VD-83, VD-99; [T-04](../tasks/T-04-held-out-keeper.md) | None. The models of the lending of tables and of the packing are not in the repository |

## The review's six questions to the maintainer

In its order. None is taken.

| # | Question, in short | Decisions and questions it belongs to |
| --- | --- | --- |
| 1 | Provenance and known-scope completeness, in text and extracted formats, before new network features? | VD-09 (what is built first), VD-04; S7-B1 waits for the maintainer's approval |
| 2 | Structured anchors and a state for each goal in S7-T5, with no promise about the truth of a sentence? | VD-54, VQ-101, VQ-302; [S7-T5](../../journey/03-next.md) |
| 3 | Words first, on the processor, local by default; vectors, cache and extractors each switched on; one versioned evidence contract? | VD-10, VD-58, VD-60; D6 and D7 of the plan of 6 December are ruled |
| 4 | May a change of rights end old pages before the text is erased? | VD-90, VD-92; SPEC-RIGHTS-06. No row asks exactly this |
| 5 | Commerce first as one row for each offer, with the product as an explicit group? | VQ-113, VD-55, VD-57 |
| 6 | The wide managed deployment only after these? | VD-09, VD-94, VQ-310, VQ-311 |

## Not done here

No engine code changed. The design changes (R2, R3, page two) are sentences and test lines; nothing of them was built or run beyond the arithmetic of the worked cases. The long run of the retention model was not repeated.
