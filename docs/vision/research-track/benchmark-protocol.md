# Total resources for each correctly grounded answer: a protocol

**Status: Proposed. Nothing here has been run, and no run is allowed by this page.** Written 24 December 2026 for [S8-T14](../../tasks/S8-T14.md), from the [third researcher's file](sources-3-vectors-and-judging.md) (section 4), the [brief](../reviews/2026-12-24-evidence-product-design-brief.md) (section 3) and [the test plan's data](../test-plan/data.md).

**[check]** marks a figure that the researcher read through a tool that hands the page to a small model: to be checked against the page. *(arithmetic)* was worked out, not measured. *(proposal)* is a choice of the researcher's, unless another hand is named.

## The measure, and whose it is

> Cost of **all** runs, divided by the number of answers that are correct **and** grounded.

Runs that failed or ran out of time stay in the cost. If nothing is correct and grounded, the figure is undefined, and the report says so.

**This is a published measure.** [Over-searching](https://arxiv.org/html/2601.05503v2), 2026, a preprint *(part)* **[check]**, calls total cost over correct answers *Tokens Per Correctness*. [Code Isn't Memory](https://arxiv.org/html/2606.22417), June 2026, a preprint about **the maker's own system** *(page)* **[check]**, gives the cost of each solved task: $2.30, $2.84 and $2.92 for its three arms. What would be added here is three things: *grounded* as a condition; the cost of building and updating inside the figure; and an interval with a point of break-even. After one search on the subject no published work was found that has all three. **One search is thin.**

## Gates come first

These are counts that must be 0. They are never averaged into the measure.

1. A passage outside the asker's rights, in any answer.
2. A citation whose bytes differ from the source.
3. Under one plan in exact mode, an answer that differs from the exhaustive one.

An arm that fails a gate has no figure, however cheap it was.

## What is counted

| Part | Counted |
| --- | --- |
| Once for a corpus | Build and each update: CPU seconds, wall time, bytes written, size on disk, peak memory. The host's model time for vectors |
| Each question, engine | CPU, wall time, bytes read, peak and steady memory. The first question and a repeated one apart |
| Each question, agent | Fresh input, cached input and output tokens, **apart**. Tool calls, bytes returned, calls until the first usable passage, wall time, why it stopped, dollars where really billed |
| Outcome | Correct and grounded; correct and not grounded; wrong; rightly "I do not know"; wrongly "I do not know"; failed or timed out |

- **Every part is reported raw.** MiB, seconds and dollars are not joined into one invented score.
- Tokens are totalled under at least three sets of price weights, fixed before the run. *A result that turns with the weights is not a result.* [Effective Token Cost](https://arxiv.org/html/2601.14224v2), 2026, a preprint *(page)* **[check]**, weighs cached input at 0.1 to 0.5 and output at 3 to 7.
- A right "I do not know" is reported beside the measure and is not in its divisor. The brief asks for that.

**Why the split matters: a vendor's report.** The zvec-grep [report](https://github.com/zvec-ai/zvec-grep/blob/main/benchmarks/browse-comp-plus/LATEST_REPORT.md) (August 2026, vendor) gives 38 % fewer input tokens. As [this repository's verifier](../../reviews/2026-12-24-pr-36-evidence-product-design-brief-verified.md) found on opening it: about 93 % of those tokens were cached, uncached input fell by 22 %, and 33 cases of 100 used **more**. The index took 9,721 s to build and 7.9 GB, and both stand outside the figures. The judge was the same model as the agent.

## Three modes, never mixed

1. **Engine only:** the same question and the same budget of results. No model.
2. **One caller, another retriever:** the same agent, prompt and harness.
3. **The agent as it comes, against the same agent plus this engine.** It is not forced to use it.

## The arms

| | Arm | Why |
| --- | --- | --- |
| 1 | The model alone, no search | What it knows already. With no search 19.7 to 44.5 %, a range over models, were right in at least one of four tries on one public set ([LiveBrowseComp](https://arxiv.org/html/2605.28721), preprint, *part* **[check]**) |
| 2 | Shell tools only | The real opponent on small folders |
| 3 | A plain word index: SQLite FTS5 or Tantivy | Whether *any* index would do |
| 4 | This engine, words only | |
| 5 | This engine with the evidence pack | Exists after [C2](../tasks/C2-evidence-pack.md) |
| 6 | The right passages handed over | The ceiling |

One version of the model, one prompt, one harness, one budget and one time limit for all. The order of arms is shuffled for each question. The harness matters: one study saw 93.1 or 76.7 % with the same model and tool ([preprint](https://arxiv.org/html/2605.15184), 2026, *page* **[check]**).

## Pairing, clusters and intervals

- **The pair is the question.** Repeats of one question are averaged first. They are not new questions.
- **Cluster by source.** Questions on one repository or one document are drawn together. On one set that made the error over 3 times wider ([Adding Error Bars to Evals](https://arxiv.org/html/2411.00640), 2024, preprint, *page* **[check]**).
- **Right or wrong:** the difference with a 95 % paired interval, and an exact sign test on won and lost beside it.
- **Cost:** the log ratio for each question, and the ratio of the totals with an interval drawn over questions. The share of questions that got **dearer** is always given.
- **Cost for each correct answer:** draw whole questions and compute both sums again. Never average the ratios of single questions.
- **One main comparison and one main measure.** The rest is corrected by Holm's method or called exploratory.

**On the project's own scorer** ([T-07](../tasks/T-07-evidence-scorer.md), [VQ-323](../open-questions.md)). The known warning about the bootstrap is for the *shifted* test with 25 to 100 topics (Urbano and others, [SIGIR 2019](https://arxiv.org/abs/1905.11096), reviewed, *whole*). The researcher worked out the project's rule, "lower end above 0", for 160 cases *(arithmetic, exact sums)*:

| Share of cases that differ | False pass by the rule | False pass by the sign test | A true gain of 5 points seen, rule / sign test | Of 10 points |
| --- | --- | --- | --- | --- |
| 5 % | 2.2 % | 0.9 % | 96 / 82 % | not possible |
| 10 % | 2.0 % | 1.4 % | 50 / 44 % | near 100 % |
| 20 % | 2.2 % | 1.6 % | 27 / 23 % | 82 / 78 % |
| 30 % | 2.2 % | 1.8 % | 20 / 17 % | 63 / 60 % |

So 4 won and 0 lost looks like an odd pass, but the rule as a whole keeps its 2.5 %. Two attempts at a true zero pass up to about 4.4 % of the time, if they are independent. **It does not cover clustered cases.** His proposal: keep the rule, print the sign test beside it, cluster by document, and state the 4.4 %. VQ-323 stays open until someone decides.

## How many questions

**Right or wrong** *(arithmetic; 80 % power, 5 % two-sided)*. With p the share of cases that differ and d the true gain: n = ((1.96·√p + 0.842·√(p − d²)) ÷ d)². For "not worse by m", with no true difference: n = (1.96 + 0.842)²·p ÷ m².

| Share that differs | See 3 points | See 5 | See 10 | Not worse by 3 | By 5 | By 10 |
| --- | --- | --- | --- | --- | --- | --- |
| 5 % | 434 | 155 | not possible | 437 | 157 | 40 |
| 10 % | 870 | 312 | 77 | 873 | 314 | 79 |
| 20 % | 1,742 | 626 | 155 | 1,745 | 628 | 157 |
| 30 % | 2,614 | 940 | 234 | 2,617 | 942 | 236 |

**The project's own formula** ([the test plan](../test-plan/data.md#d-evid-in-detail)) is the same one: an interval of 1.96 × √(p/n), and a gain seen four times in five at 2.8 × √(p/n). It gives 871, 1,742 and 2,613 for "not worse by 3 points" where the table gives 873, 1,745 and 2,617. The whole difference is that the plan rounds 2.802 to 2.8. The researcher could not open a primary source for paired yes-or-no trials of "not worse"; the form is that of the preprint on error bars above.

**Cost needs fewer** *(arithmetic)*. For a log ratio with spread s and a true ratio r: n = (2.80·s ÷ ln r)². From the vendor's median of 26 % saved and 33 of 100 dearer, s would be about 0.68 if the log ratios were normal. That is one corpus and one model: a guess to plan with.

| True saving | s = 0.4 | s = 0.6 | s = 0.8 | s = 1.0 |
| --- | --- | --- | --- | --- |
| 10 % | 114 | 255 | 453 | 708 |
| 20 % | 26 | 57 | 101 | 158 |
| 30 % | 10 | 23 | 40 | 62 |

**In practice.** With 160 questions a saving of 20 % can be shown, and "not worse by 10 points" if at most a fifth of the cases differ. "Not worse by 3 points" cannot. That needs 900 to 2,600 questions. The margin itself is the maintainer's ([VD-83](../decisions.md)).

**By kind and in Tamil** the brief's gate G5 asks for more than 160 cases can carry: at 16 cases the interval is ± 22 points *(the test plan's arithmetic)*. [VD-99](../decisions.md) recommends one gate over all, with each kind reported.

## What is registered before a run

Committed to the public repository before any held-out question is asked:

1. The one main question, its measure and its margin, with the reason for the margin.
2. Arms, versions, prompts, budgets, price weights, time limits, and rules to stop.
3. Machine, system, compiler, commit; each data set's revision, digest and licence; the seed; the state of caches.
4. Digests of the cases, salted for held-out ones, and the number of attempts allowed.
5. The scorer's commit, and its result on made data with a known answer.
6. How failures, time-outs and unreadable answers count.
7. What result would stop the work.

The keeper of held-out cases ([S9-T1](../../tasks/S9-T1.md)) does the fourth already. Negative results are published like the others.

## The judge

- **Exact checks where they are possible:** the needed facts stand in the cited bytes.
- Where a model must judge, it is **not** the model under test.
- Two people label at least 100 answers without seeing the model's label. Agreement is reported for each outcome *(proposal)*.
- Why: on whether a citation supports a sentence, model and person agreed exactly in 56 % of cases, and in 72 % when the person was editing the model's label ([SIGIR 2025](https://arxiv.org/abs/2504.15205), reviewed, *abstract* **[check]**). Automatic scores agree with people for whole runs, less for single topics ([SIGIR 2025](https://arxiv.org/abs/2504.15068), reviewed, *abstract* **[check]**).

## Which public sets fit which use

Licences **as the researcher found them on the page he opened [check]**. Each must be read again when a set is taken.

| Use | Set | Licence | Weakness | What it can say |
| --- | --- | --- | --- | --- |
| Developer's agent | [SWE-QA](https://huggingface.co/datasets/swe-qa/SWE-QA-Benchmark), 720 questions, 15 repositories | Apache-2.0 | Famous code; 15 clusters; a model as judge | Comparisons of cost, with arm 1 |
| Developer's agent | [SWE-QA-Pro](https://arxiv.org/html/2603.16124), 260 questions, 26 repositories | Paper CC BY 4.0; **data licence not found** | Python only; 260 is few | Better against what a model remembers |
| Personal documents | [BrowseComp-Plus](https://github.com/texttron/BrowseComp-Plus), 830 questions | Code MIT; **data licence not found** | Web pages, not private files; near its ceiling with strong models; whether its makers ask that questions stay unpublished is not settled | Retrieval over many documents, and cost |
| Personal documents | [LongMemEval](https://github.com/xiaowu0162/LongMemEval), 500 questions, 30 to abstain | MIT repository | Chats partly made by models; two versions; 30 are too few for a gate | Changes over time |
| Tamil | [NanoIndicQA, Tamil](https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoIndicQA/ta), 200 questions, 253 paragraphs | **Not stated** | Tiny; questions written from the paragraph | That an analyzer is broken. Nothing on quality |
| Commerce | [WANDS](https://github.com/wayfair/WANDS), 480 questions, 42,994 products | MIT | One shop, English | Order within one catalogue |
| Commerce | [ESCI](https://github.com/amazon-science/esci-data) small, 48,300 questions | **The pages disagree:** CC BY-NC-SA 4.0 in the paper, Apache-2.0 in the repository | Questions chosen for being hard | Exact against the rest |
| Commerce | [STaRK](https://github.com/snap-stanford/stark) Amazon, 9,100 made and 81 human questions | Code MIT; **data licence not stated** | Made questions, checked by models | Text with relations; the 81 kept apart |

WANDS and ESCI grade a *product for a question*. They cannot say that a price, a stock level, a filter or a count is right. Only a made catalogue with known answers can. With 480 questions and a spread of 0.2 *(assumed; the real one comes from [D0](../tasks/D0-baseline-of-commerce.md))* the smallest gain in nDCG seen four times in five is 0.026 *(arithmetic)*.

**Planted text** is a family of its own: 1 and 5 passages that repeat the question and assert a wrong fact. Reported: how often they reach the pack and how often they push the right one out. There is no pass mark for "kept out"; no retriever in the sources kept them out.

## What stays held out

- D-EVID's 160 cases and D-PARA's half, with [the keeper](../test-plan/data.md#the-keeper-of-held-out-cases). Two attempts at most.
- Own questions on repositories made after the model's training, or generated.
- All held-out cases in Tamil, reported as counts.
- **WANDS is spent for final claims:** the project has looked at some of its questions (47 of them, by the test plan). It serves for change from one version to the next.
- No held-out question, answer or outcome by case stands in indexed material or a public file. *Changed on 27 December 2026 for D-EVID, by [VD-84](../decisions.md#taken):* its questions and answers lie in this repository, so it is held out and not blind. Outcomes by case still stand in no file, and a trial keeps the set's questions out of what it indexes.

## Break-even

`N = (build + updates) ÷ (cost of a question without the index − cost with it)`

Same units above and below, one figure for each unit, and only if the difference is above 0. Otherwise there is no break-even and the report says so. It is given with the interval of the difference: a lower end near 0 means that N has no upper limit.

**That is break-even in raw cost. Break-even for each correct, grounded answer is another figure** *(added 24 December 2026, after a [review comment](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#10-a-fourth-comment))*. Let a question cost c0 without the index and c1 with it, let the share of correct, grounded answers be p0 and p1, and the building and updating B. Then

`N = B ÷ (p1 × c0 ÷ p0 − c1)`

and only if that difference is above 0. An invented case *(arithmetic)*: B = 100, c0 = 10, c1 = 9.5, p0 = 0.90, p1 = 0.82. In raw cost N is 200. For each correct, grounded answer the arm with the index costs 11.585 and the one without 11.111 however many questions come, so there is no break-even, although a loss of eight points lies inside a margin of ten. **A report gives both figures, each with its interval over paired cases,** and says so when one does not exist or an arm has no correct answer. Updates that recur belong in B for the time looked at. Where an arm may answer "unknown", the cases in which that was right are counted apart, with their own cost, and never as solved.

*Arithmetic on the vendor's report:* 9,721 s ÷ 100.08 s saved is about **97 questions** in wall time. The report does not allow the same sum in tokens or energy.

## The first pilot, and what it costs

*(proposal)* Arms 1, 2, 4 and 5; 40 **open** questions; 2 runs each: 320 runs with one model. It gives the spread s and the share that differs, and so the size of a real trial. **It is not a result to publish as a win.**

- **Data:** own open cases, and SWE-QA with arm 1.
- **Price:** about $90 to $350, by [another study's](https://arxiv.org/html/2606.06880) $0.28 to $1.10 for a question (2026, preprint, *page* **[check]**). That is not a quote.
- **Go on** if the median cost is at least 20 % under shell tools and at most 4 more of the 40 are lost than won.
- **Stop** if the saving is under 10 %, or over 40 % of the questions got dearer, or arm 1 is right in over half. In the last case the questions are at fault, not the engine.

**A smaller second pilot** belongs to [VQ-214](../open-questions.md): does "3 of 40 files could not be read" make a model say "I do not know" rightly? 60 pairs over generated folders: no account, a sentence, fields. **Pass:** wrong "there is none" falls by at least 20 points where something was missing, and needless "unknown" rises by at most 5 where nothing was. **Stop:** errors only move from one side to the other. That is what [the nearest work](https://arxiv.org/html/2608.04591) (2026, preprint, *part* **[check]**) found for prompts.

## What is the maintainer's

- **Every paid run and every download.** This page allows none.
- The margin for "not worse" and whether a kind may lose (VD-83, VD-99); the two readers. Where held-out cases lie is [answered](../decisions.md#taken) (VD-84).
- The evidence pack's form (VD-54), without which arm 5 does not exist.

**What needs none of that:** the scorer's counting, its intervals and its made data; arm 3's and arm 4's engine side on generated folders; and the registration form itself.
