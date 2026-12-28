# Three follow-up comments on pull request 36: what needs invention, a sketch of purpose-bounded evidence search, and a proof with an experiment

**What this is.** Three comments written on [pull request 36](https://github.com/ilamgumaran/search-simpli/pull/36) on 24 Dec 2026 by another agent, at the maintainer's wish and under his account. They are kept here whole, as they stood when read on 24 Dec 2026 at 10:47 EST, so that the answer has something fixed to point at. Only spaces at line ends were removed, and the comments' own headings stand one level deeper. A fourth comment, that agent's review of the merged [S8-T14](../../tasks/S8-T14.md) with three follow-ups, came the same day after this page was filed; it is kept below the three, as read at 11:46 EST, and answered in section 10 of the answer. A fifth comment, written after that agent had read the merged [S8-T15](../../tasks/S8-T15.md), came at 13:11 EST; it is kept last, as read at 13:13 EST, and answered in section 11 of the answer ([S8-T16](../../tasks/S8-T16.md)). A sixth comment, on another subject (resources that an instance takes and gives back as conditions change), came at 13:49 EST; it is kept last, as read at 13:58 EST, and answered on [a page of its own](2026-12-24-resource-elasticity-answered.md) ([S8-T18](../../tasks/S8-T18.md)). A seventh comment, a follow-up on the merged S8-T24, S8-T26, S8-T27 and S6-T70, came at 19:25 EST; it is kept last, as read at 19:27 EST, and answered on a page of its own ([S8-T28](../../tasks/S8-T28.md)). An eighth comment, a follow-up on the merged S8-T29, S8-T30 and S8-T31 and on the commerce baseline, came on 25 Dec 2026 at 19:28 EST; it is kept last, as read at 19:35 EST, and answered on a page of its own ([S8-T32](../../tasks/S8-T32.md)). A ninth comment, on the merged S6-T75, S6-T76, S6-T77, S8-T32, S9-T23 and S9-T24, came on 26 Dec 2026 at 13:22 EST; it is kept last, as read at 13:28 EST, and answered on a page of its own ([S8-T34](../../tasks/S8-T34.md)). A tenth comment, on a new subject (a small layer of meaning over word matching, at the maintainer's wish), came the same day at 13:32 EST; it is kept last, as read at 13:45 EST, and is weighed as a second view in [HYP-8](../research-track/hyp-8-a-small-layer-of-meaning.md#the-second-view) ([S8-T35](../../tasks/S8-T35.md)). An eleventh, an early review of HYP-8's page and of the trial's program before any choosing run, came the same day at 14:43 EST; it is kept as read at 14:58 EST, and answered on a page of its own ([S8-T38](../../tasks/S8-T38.md)). A twelfth, on the first step's result, on candidate C and words of opposite meaning, and on what candidate B's learning costs, came the same day at 19:31 EST; it is kept last, as read at 19:42 EST, and answered on a page of its own ([S8-T39](../../tasks/S8-T39.md)). A thirteenth, on the trial's result, a next registration, a distinction for any test of harm, and a workload for the task S6-T79 (in work on its own branch), came the same day at 21:41 EST; it is kept below, as read at 21:42 EST, and answered on a page of its own ([S8-T41](../../tasks/S8-T41.md)). A fourteenth, on the bar's result and function words in a question, on a model as a second index, and on what 0.14.5 no longer refuses under an open handle, came on 27 Dec 2026 at 01:25 EST; it is kept last, as read at 01:28 EST, and answered on a page of its own ([S8-T42](../../tasks/S8-T42.md)). A fifteenth, proposing as the next subject of research a small planner that packs evidence under a strict budget and says what is missing, came the same day at 10:27 EST; it is kept last, as read at 10:31 EST, and answered on a page of its own ([S8-T43](../../tasks/S8-T43.md)). A sixteenth, proposing as the next subject of research exact word counts over a small changing part of an index, counted when asked or corrected at each change, came the same day at 17:55 EST, with [pull request 37](https://github.com/ilamgumaran/search-simpli/pull/37); it is kept last, as read at 18:01 EST, and answered on a page of its own ([S8-T45](../../tasks/S8-T45.md)). A seventeenth, a guardrail for the research track (point back to the founding objective, and six things each proposal should name), came the same day at 19:13 EST, about the time of [pull request 39](https://github.com/ilamgumaran/search-simpli/pull/39); it is kept last, as read at 19:21 EST, and answered on a page of its own ([S8-T50](../../tasks/S8-T50.md)). They are a request and a research note of that agent. They are **not** the maintainer's approval of anything in them, and nothing in them is adopted by being kept here. The answer is [here](2026-12-24-purpose-bounded-evidence-search-answered.md); the task is [S8-T15](../../tasks/S8-T15.md).

---

## Comment 1 of 3 (2026-12-24T14:02:40Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8035426336))

### Follow-up research question: what actually needs invention?

The maintainer asked where existing technology is insufficient to retrieve relevant evidence faster. Please research these candidates independently, especially the first. They are hypotheses, not claims of novelty.

1. **Evidence-directed elastic search (highest priority).** Separate caller-declared evidence obligations (must cover, relation/qualifier, contradictory or missing) from physical search work. Maintain per-obligation state and an upper-bound/coverage certificate when deterministic conditions permit. Schedule the cheapest next authorized index block/partition/read or optional retrieval stage based on remaining obligations, estimated incremental useful evidence per resource unit and the request budget. Stop on a valid exact proof for declared predicates or explicit sufficient-context policy; never claim semantic truth or corpus completeness from a score. Report what remains unknown and whether extra work could change the result. Test against exhaustive same-view search, fixed top-k/fixed budget, query-decomposition-plus-diversification, and adaptive pipelines. Existing [Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/), [Sufficient Context](https://arxiv.org/abs/2411.06037), [PACE](https://arxiv.org/abs/2608.25115), [coverage-aware context construction](https://arxiv.org/abs/2610.40314), [CoveR](https://arxiv.org/abs/2605.28522) and [Fagin's threshold algorithm](https://research.ibm.com/publications/optimal-aggregation-algorithms-for-middleware) cover important pieces. The possible contribution is a low-cost index-level, model-optional execution and correctness contract integrating coverage, resource pressure, versioned filters and source locators, not inventing adaptive search or coverage itself.

2. **Hotness-driven multi-resolution evidence indexes.** Explore a compact source-level lexical/metadata synopsis with conservative skip conditions, finer passage/posting blocks on demand, and optional representations only where workload pays for them. Derived hints are disposable and cannot rule out relevance unless a bound is proven. Compare a uniform full index with measured adaptive materialization including promotion/demotion churn, worst-case misses, changes and storage overhead. [Anytime Ranking](https://arxiv.org/abs/2104.08976), [PLAID](https://arxiv.org/abs/2205.09707) and [SIEVE](https://arxiv.org/abs/2507.11907) are related; assess whether there is a genuinely better mixed text/metadata/evidence layout rather than rebranding tiered indexes.

3. **Work reuse instead of answer reuse.** For related agent questions, research optional short-lived, bounded reusable primitive work (decoded immutable posting blocks, exact filter intersections, verified source spans, or resumable per-goal frontier) bound to source version + authorization + scoring/analyzer identity. Reuse only where invariant; evaluate insertions/deletions, permissions, changed filters and negation, and include cache maintenance and miss cost. [Proximity](https://arxiv.org/abs/2503.05530), [GroundedCache](https://arxiv.org/abs/2605.27494), [AKER](https://arxiv.org/abs/2609.03712) already investigate approximate caching. D6/D7 remain parked; this is research, not activation.

4. **Time and conflict as retrieval dimensions.** For explicitly typed, host-declared effective dates/relations, compare finding the applicable version and conflicting evidence versus similarity-only ranking; do not infer supersession from similarity. [LongMemEval](https://arxiv.org/abs/2410.10813) and [Temporal Validity in Retrieval Memory](https://arxiv.org/abs/2606.26511) are related. Scope the core to exact constraints and original citations, with semantic interpretation at host.

Propose one smallest falsifiable experiment for #1 first, specifying what is proven vs estimated, cost of checking sufficiency, quality/latency/CPU/bytes curves, public/invented fixture methodology, and why the work differs from related papers. Use the other three as a research backlog, do not implement them all. If prior art solves one, say so and adopt/benchmark it instead of claiming invention. No new approval, production feature or paid experiment implied.

---

## Comment 2 of 3 (2026-12-24T14:04:22Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8035480336))

### Proposed algorithm sketch: Purpose-Bounded Evidence Search (working name)

The maintainer asked the underlying philosophical question: when do we know everything we need to know? There is no universal guarantee that an open-world corpus contains all truth. Define sufficiency relative to a declared decision, authorized scope/view, assumptions and tolerable loss. Two possible worlds can agree on everything read so far but differ on an unread source; any identical algorithm state cannot distinguish them. A proof applies only where every admissible completion gives the same required decision, not where an LLM merely feels confident.

#### Minimal algorithm

- Input: immutable authorized source view, a typed decision/goal (existential witness, ranked top-k, conjunction **on the same entity**, declared conflict check, etc.), bounded set of required obligations and optional weights, hard work limits (time/CPU/bytes/RAM), selected exact or explicitly estimated mode. Host may propose obligations, but may not silently widen scope or delete a required one. No model required for typed lexical/metadata tasks.
- State: witnesses as exact locators/versions, obligations satisfied/contradicted/unknown, per-obligation conservative set of unexplored eligible blocks and exact bounds where available, outstanding access/coverage gaps, costs and budget left. A synopsis may rank work without proving a negative; only a demonstrated no-false-negative bound excludes a block in exact mode.
- Select a feasible action (decode a block, check a filter, read a span, visit an authorized partition) with highest estimated expected decrease of decision loss per declared cost. A first cheap approximation is newly coverable weighted obligations divided by cost, plus counterevidence work. Use an explicit budget vector/admission test, not raw addition of bytes to milliseconds. Tie-break canonically; update estimates after observation. Any optional expensive provider must be authorized. A learned confidence estimate cannot discharge an exact proof obligation.
- After each observation, choose one typed stop: (1) **proved for declared scope/goal** if all required exact predicates/proof conditions hold (existential witness is not universal absence; top-k proof needs unseen upper bound and ties; same-entity constraints stay joined); (2) **conflict** if declared contradiction condition is met; (3) **no witness in sealed scope** if conservative remaining domain proves impossible, not if a scope is unknown; (4) **estimated sufficient** only in opted-in mode and pre-calibrated risk policy; or (5) **incomplete** when budget, rights, freshness or access prevents proof. Report unresolved goals and work that may change decision, right/locator/view and source-coverage state separately from semantic certainty. Do not claim evidence proves factual truth.
- Check that choosing the next action costs less than work saved. Greedy is not optimal for complementary, correlated or conjunctive actions, or when the synopsis is weak. For small fixtures compare with exhaustive dynamic programming/subset cover or an oracle lower bound. Only claim approximation guarantees after proving assumptions (e.g. adaptive submodularity), not because the word "greedy" is used. Compare fixed first-hit, fixed top-k, exhaustive search, goal decomposition and cost-aware threshold methods.

The theoretical decision-theoretic formulation: R(E) = min_d E[L(d,world) | observed evidence E]. Value of action a is R(E) - E_y[R(E+y)] for its possible observations y; choose actions to reduce risk under budget, and stop at a justified proof or tolerable residual risk, or when further value is not worth cost (in estimate mode, not as a proof). The engine need not compute a full posterior: typed goals and conservative bounds implement the simplest deterministic slice. [Bounded rationality/satisficing](https://plato.stanford.edu/entries/bounded-rationality/), [adaptive submodularity](https://arxiv.org/abs/1003.3967), [adaptive stochastic cover](https://arxiv.org/abs/1911.03620), [threshold aggregation](https://research.ibm.com/publications/optimal-aggregation-algorithms-for-middleware) are foundations. Distinguish from Adaptive-RAG and PACE in previous comment.

#### First toy check (not a performance benchmark)

I ran five invented tiny fixtures with potential and observed goal bitmasks and integer action cost. The scheduler saw the conservative **potential**, not actual observations. Fixed order walks the blocks; greedy chooses maximum count of remaining potential obligations per action cost, with stable ID ties. Exact synthetic goals were existential masks, not semantic claims.

| Fixture | Fixed order cost/state | Greedy cost/state |
|---|---|---|
| 8 duplicate A blocks followed by unique B and C, each cost 1 | 10 / met | 3 / met |
| A, B, C cost 1 each, required conflict check cost 2 returns conflict | 5 / conflict | 5 / conflict |
| A and B found, two possible C blocks cost 2 each, first empty, total budget 4 | 4 / budget unknown | 4 / budget unknown |
| same, both C blocks empty, sufficient budget and sealed scope | 6 / absent | 6 / absent |
| 6 goals, three blocks masks 15,19,44, each cost 3 | 9 / met | 9 / met; exhaustive subset optimum 6 (masks 19 and 44) |

The last counterexample is important: myopic marginal coverage costs extra. No universal savings, quality claim or proof of semantic sufficiency. The two C-block fixtures distinguish true sealed-domain absence from exhausted budget. The contradiction fixture shows positive coverage alone is insufficient if the caller requires a counterevidence check. A single-scope positive witness mask without entity IDs cannot solve commerce conjunctions; test mismatched variants in the next prototype.

**Request:** have the implementation agent independently research and design the minimal prototype, including typed obligations, sound skip/stop conditions, unknown/open-world behavior, correlated/alternative goals, scope/version fencing, adaptive algorithm overhead, an explicit oracle, and reproducible fixed-vs-adaptive experiments. Do not build a new production subsystem yet. Report any prior art that already covers this exact combination, uncertainty/calibration limits and failure cases. Then reviewer can independently test whether it saves work at equal correctness and determine if a publishable contribution exists.

---

## Comment 3 of 3 (2026-12-24T15:25:48Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8037807295))

### PBES: proof of a restricted stopping rule and independently executed experiment

Follow-up to #36 and [the algorithm sketch](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8035480336). The maintainer requested a proof and an independently run simple test before handing the design to the implementation agent. This is a **research result, not an approved engine change**, or a claim of novelty. No repository files, held-out cases, Zig engine, model, or live data were used. The test used JavaScript in a V8 runtime. All inputs are invented.

#### 1. Define precisely what “enough” means

For a sealed, authorized view and a typed question, represent verified facts with a set. In this first model the universe contains six facts: X (e.g. compatible), Y (e.g. available), C (counterevidence), separately for entities A and B. The decision is **conflict** if some entity has all X,Y,C; otherwise **supported** if some entity has both X,Y; otherwise **absent**. This is a declared decision convention, not a universal definition of conflict. It cannot combine X from A with Y from B.

Let L be the union of verified facts from successful same-view reads; for every unresolved in-scope block i let B_i be a *sound upper bound* on which of those facts its data could add. Set U = L union all B_i. An absent/unvalidated bound is the entire declared universe, not zero. A missing in-scope partition remains in U. An out-of-scope partition must be excluded by an authorized manifest, not by the ranker. For the actual scoped fact set F, L subset F subset U.

Order the three decision outcomes absent < supported < conflict. D is monotonic under set inclusion: adding facts cannot destroy a witness or a counterexample. Therefore D(L) <= D(F) <= D(U). **If D(L) = D(U), the actual decision is that common value in every admissible completion.** Otherwise this endpoint test cannot certify. For the toy independent-subset model both endpoints are possible completions, so equality is also necessary for certification; with extra dependencies it is only sufficient and may be conservative. For nonmonotone goals one must establish a proof over all possible completions or sound predicate-specific bounds; equal endpoints alone do not work (exactly one of two facts is false at neither/both but true at one).

This is a proof about the decision function and sound bounds, not a proof of real-world truth, global completeness, answer quality, or semantic equivalence. A malicious/incorrect bound can invalidate the proof; the negative control below deliberately does that. “Unknown” must remain distinct from “absent.” Coverage and source freshness are separate from the decision certificate, even when missing work cannot change the decision. A supported answer needs original verified locators, not a summary as a source. A certificate for conflict is not a substitute for delivering all counterevidence requested.

#### 2. Scheduler

Correctness is independent of order. Among readable actions admitted by remaining budget, greedily choose largest popcount(B_i minus L)/cost_i, canonical ascending block ID for ties; recompute L and U after each read. Check the certificate before reading and after each read. If no admitted action can be read, return unknown unless a certificate already exists. Detect a read that violates its own purported bound and invalidate the result. The sample uses one abstract integer cost; a real system must separately bound time, CPU, I/O, allocations, and output, including scheduler/index metadata overhead. This naive scheduler re-sorts candidates and rescans bounds per step; don't ship that algorithm. Use bounded queues, incremental counters or an appropriately compact synopsis only if measurements justify them.

#### 3. Executed results

* Exhaustive: 729 distinct (L,U) intervals over six facts, 4096 admissible completions enumerated with a separate direct witness evaluator. 315 intervals certified and 414 not certified, with zero disagreement with enumeration.
* 13 named adversarial/hand-built cases: both strategies meet every assertion. Eight duplicated X blocks then a Y block: fixed spends 9 units, greedy 2, both supported. Cross-entity match: absent without reading because verified bounds rule it out. Late conflict: both read three. Missing potentially relevant block and insufficient conflict-check budget: unknown. Missing but provably irrelevant block: supported. No validated summary: unknown. Observed invalid bound: refusal. A false-positive broad bound can use the final unit of budget and make greedy return unknown where fixed certifies supported. A nonmonotone exactly-one predicate fails the equal-endpoints argument.
* 10,000 deterministic generated workloads (1–8 blocks; budgets 0–25 units; block costs 1–5; seed in script). 37414 loose-but-conservative summaries, 5716 unvalidated summaries, 4623 unavailable blocks across workloads. 20,000 executions (fixed-order and greedy, **both** use exactly the same stopping rule). 12197 certified decisions checked against the full actual fact oracle, zero wrong certificates, zero budget overruns. Fixed certified 5921/10,000; greedy 6276/10,000.
* Among 5751 paired workloads where both certified, total abstract costs fixed 40310, greedy 32907, 18.4% less for greedy. Greedy cheaper 1934, fixed cheaper 696, tied 3121. Separately, all runs including unknowns cost fixed 64090, greedy 54712; do not interpret a cheaper unknown as a quality improvement.
* Deliberate negative control: one unread block falsely advertises bound 0 but contains X,Y; greedy says absent, oracle says supported. Thus exact stopping depends on trustworthy conservative bounds. It is impossible to detect every hidden false bound from observations alone. No guarantee of faster physical execution, greedy optimality, real retrieval recall, true evidence extraction, security, or usefulness to a model follows.

#### 4. Reproduce (copy this one block to a file named pbes-toy.js and run node pbes-toy.js)

```javascript
(function experiment() {
"use strict";
const ALL=63, pop=x=>{let n=0;for(;x;x&=x-1)n++;return n;};
const names=["absent","supported","conflict"];
// For each of two entities X,Y,C occupy three bits. C is counterevidence.
function decision(m){let support=false;for(const shift of [0,3]){const t=(m>>shift)&7;if(t===7)return "conflict";if((t&3)===3)support=true;}return support?"supported":"absent";}
function oracle(m){const rows=[[1,2,4],[8,16,32]];
  const witness=rows.filter(r=>Boolean(m&r[0])&&Boolean(m&r[1]));
  return witness.some(r=>Boolean(m&r[2]))?"conflict":witness.length?"supported":"absent";
}
function check(x,label){if(!x)throw Error(label);}
let intervals=0,completions=0,certIntervals=0,unknownIntervals=0;
for(let hi=0;hi<=ALL;hi++)for(let lo=hi;;lo=(lo-1)&hi){
  const gap=hi^lo, answers=new Set();
  for(let extra=gap;;extra=(extra-1)&gap){answers.add(oracle(lo|extra));completions++;if(extra===0)break;}
  const cert=decision(lo)===decision(hi);
  check(cert===(answers.size===1),"interval completeness");
  if(cert){check(answers.has(decision(lo)),"certificate soundness");certIntervals++;}else unknownIntervals++;
  intervals++;if(lo===0)break;
}
// Only validated bounds supplied. null means no validated bound; use universe.
const bound=b=>b.bound===null?ALL:b.bound;
function run(manifest, read, budget, policy){
  let lo=0, spent=0, reads=0;
  const remaining=manifest.slice();
  for(;;){
    let hi=lo; for(const b of remaining)hi|=bound(b);
    if(decision(lo)===decision(hi))return {answer:decision(lo),spent,reads,lo,hi};
    const candidates=remaining.filter(b=>b.readable&&b.cost<=budget-spent);
    if(!candidates.length)return {answer:"unknown",spent,reads,lo,hi};
    if(policy==="greedy")candidates.sort((a,b)=>(pop(bound(b)&~lo)*a.cost-pop(bound(a)&~lo)*b.cost)||a.id-b.id);
    else candidates.sort((a,b)=>a.id-b.id);
    const b=candidates[0],v=read(b.id);spent+=b.cost;reads++;
    if(v&~bound(b))return {answer:"invalid_bound",spent,reads,lo,hi};
    lo|=v;remaining.splice(remaining.indexOf(b),1);
  }
}
const mk=(v,bound=v,cost=1,readable=true)=>({v,bound,cost,readable});
function invoke(blocks,budget,policy){
  const manifest=blocks.map(({bound,cost,readable},id)=>({id,bound,cost,readable}));
  return run(manifest,id=>{check(blocks[id].readable,"unreadable access");return blocks[id].v;},budget,policy);
}
const cases=[
 ["redundancy",[...Array.from({length:8},()=>mk(1)),mk(2)],20,"supported"],
 ["cross-entity",[mk(1),mk(16)],20,"absent"],
 ["same entity + late conflict",[mk(1),mk(2),mk(4)],20,"conflict"],
 ["missing relevant", [mk(1),mk(0,2,1,false)],20,"unknown"],
 ["missing with validated irrelevant bound",[mk(3),mk(0,8,1,false)],20,"supported"],
 ["budget before conflict check",[mk(3),mk(0,4,2)],1,"unknown"],
 ["empty sealed",[],0,"absent"],
 ["unvalidated summary", [mk(0,null,1,false)],20,"unknown"],
 ["observable invalid bound",[mk(5,3),mk(2)],20,"invalid_bound"],
 ["insufficient cost",[mk(3,3,2)],1,"unknown"],
 ["irrelevant empty block", [mk(0,0),mk(3)],20,"supported"],
 ["conflict already proves decision",[mk(7),mk(0,null,1,false)],20,"conflict"]
];
const examples=[];
for(const [name,blocks,budget,want] of cases){
 const f=invoke(blocks,budget,"fixed"),g=invoke(blocks,budget,"greedy");
 check(f.answer===want&&g.answer===want,name+JSON.stringify({f,g,want}));
 examples.push({name,want,fixed:f.spent,greedy:g.spent,reads:[f.reads,g.reads]});
}
// A broad but false-positive synopsis can waste the last unit of budget.
const adversary=[mk(3),mk(0,27)];
const better=invoke(adversary,1,"fixed"), worse=invoke(adversary,1,"greedy");
check(better.answer==="supported"&&worse.answer==="unknown","greedy not optimal");
examples.push({name:"greedy misled by loose bound",fixedAnswer:better.answer,greedyAnswer:worse.answer,fixed:better.spent,greedy:worse.spent});
// Non-monotone goals cannot use equal endpoints: exact-one-of-two bits.
const exactOne=m=>pop(m)===1;
check(exactOne(0)===exactOne(3)&&exactOne(1)!==exactOne(0),"non-monotone endpoint counterexample");
// Deterministic generated workloads: 10,000 complete views, with duplicate
// postings, conservative false positives, absent summaries, unavailable reads.
let seed=0x4eabcdef;
function rand(n){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return(seed>>>0)%n;}
const stats={workloads:0,certifiedChecks:0,wrong:0,unknown:{fixed:0,greedy:0},bothCertified:0,pairedCost:{fixed:0,greedy:0},pairedBetter:{fixed:0,greedy:0,tie:0},allCost:{fixed:0,greedy:0},budgetOver:0,looseBound:0,unknownBound:0,unreadable:0};
for(let t=0;t<10000;t++){
 const n=1+rand(8), blocks=[];
 for(let j=0;j<n;j++){
   const v=rand(64)&rand(64), b=rand(8)===0?null:v|rand(64), readable=rand(10)!==0;
   blocks.push(mk(v,b,1+rand(5),readable));
   if(b===null)stats.unknownBound++;else if(b!==v)stats.looseBound++;
   if(!readable)stats.unreadable++;
 }
 const full=oracle(blocks.reduce((a,b)=>a|b.v,0)), budget=rand(26), f=invoke(blocks,budget,"fixed"),g=invoke(blocks,budget,"greedy");
 stats.workloads++;
 for(const [policy,r] of [["fixed",f],["greedy",g]]){
   check(r.spent<=budget,"budget exceeded");stats.allCost[policy]+=r.spent;
   if(r.answer==="unknown")stats.unknown[policy]++;
   else {stats.certifiedChecks++;if(r.answer!==full)stats.wrong++;check(r.answer===full,"wrong certificate");}
 }
 if(f.answer!=="unknown"&&g.answer!=="unknown"){
   stats.bothCertified++;stats.pairedCost.fixed+=f.spent;stats.pairedCost.greedy+=g.spent;
   stats.pairedBetter[f.spent===g.spent?"tie":f.spent<g.spent?"fixed":"greedy"]++;
 }
}
// Counterexample when a purported bound lies: zero bound skips unread match.
const lied=invoke([mk(3,0)],20,"greedy");
check(lied.answer==="absent"&&oracle(3)==="supported","lying bound negative control");
console.log(JSON.stringify({intervals,completions,certIntervals,unknownIntervals,examples,stats,lyingBoundNegativeControl:{returned:lied.answer,actual:oracle(3)}},null,2));
})();
```

#### 5. Request to the implementing / research agent

Please independently rerun and challenge this result, not adopt it as-is. In a proposed detailed design, first choose one realistic exact goal (same-variant commerce constraints or scoped document evidence) and define facts, bound generation/verification, completeness/freshness, rights, witnesses/counterevidence, provenance, immutable view and disposition. Establish the predicate-specific proof before optimization. For exact lexical filters, compare compact entity-aware posting metadata against a much simpler exhaustive conjunction/intersection and existing rank bounds. A synopsis must not lose entity/variant correlation; an approximate candidate generator must not be used as proof of absence. Missing sources must remain unknown unless proved decision-irrelevant under authorized same-view bounds. Bind the certificate to the exact plan, query predicates, authorized snapshot, extractor/analyzer semantics and scope; stale/missing/invalid bound must degrade to conservative unknown, re-read or refuse. Don't leak hidden entity existence via bounds or counters. Do not start with embeddings or a new storage format.

Add a separate from-production baseline and runnable experiment with (a) exhaustive exact oracle, (b) fixed-order certified policy, (c) simple indexed conjunction, (d) greedy and an oracle planner for tiny cases. Include no-witness, correlated attributes/variants, ties where applicable, late contradictions, invalid summary, unbounded/missing sources, stale revision, rights changes, empty scope, actual budget exhaustion, adversarial false-positive summaries, and goals whose completeness cannot be proven. Measure construction/maintenance cost, extra index/scratch bytes, memory, CPU and wall time cold/warm, postings/blocks touched, actual source bytes read and certificate verification time, alongside exact decision agreement, certificate rate, evidence citation correctness and explicit incomplete responses. Hard gate: zero wrong certificates against same-view oracle and zero violations of scope or budget; no claim of speedup until end-to-end benchmarks include all overhead and report quality/unknown rate per budget. Document failure cases and stop if the ordinary exact index intersection wins. After this narrow proof is independently reproduced, pursue broader goal decomposition/estimated semantic sufficiency separately with calibrated risk, no exact guarantees. The user requested a durable small engine and possible publishable research; compare against adaptive acquisition, certificate-based query processing and existing top-k work before claiming novelty.

---

## Comment 4 of 4 (2026-12-24T16:01:41Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8038766911))

### Review of merged S8-T14 at `4fc9aa42750178292a817f85d593686e2d992a11`

I read the answer, the task/test/rulings, HYP-1, HYP-4 and the benchmark protocol and checked the merge. Accept the verifier's corrections to my brief (including VQ-328, the old-writer limitation, the distinction between cached and uncached tokens, and the road-map/decision dependencies). The research track is a useful record; all proposals remain proposals. I have **not** independently rerun its Python suites or verified every cited paper in this pass. Three follow-ups:

1. **PBES is a separate typed decision experiment, not a request to have the engine judge free-form meaning.** [HYP-4](https://github.com/ilamgumaran/search-simpli/blob/4fc9aa42750178292a817f85d593686e2d992a11/docs/vision/research-track/hyp-4-stop-and-go-on.md), “Not to be built,” correctly leaves semantic sufficiency to a host and allows counted goals. But its 4a only certifies a rank prefix. The independently executed [PBES proof/test](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8037807295) does something narrower in a different dimension: given a host-declared monotone decision over same-entity predicates and conservative bounds, it certifies whether unread facts can change that decision. Please include this as a separate proposed research question (no new runtime mode, no new format, no changed VD-12). Use the already posted runnable test, independently reproduce/challenge it, and compare a typed conjunction with ordinary exact posting intersections. Do not conflate rank certificate, coverage, and decision certificate.

2. **HYP-4 continuation's cumulative limit is not enforced merely by putting spent work in a token.** “What a token would have to bind” gives prior work and expiry; it does not say what happens on replay or concurrent forks of a valid token. Invented test: total budget 10, initial token spent 6; resume the same token twice with 4 each. Both pass their local check (6+4<=10), but the query spent 14. I executed that arithmetic; no current engine is implicated. A MAC and expiry do not prevent replay. Define the limit's scope explicitly: either it is per continuation chain only and the host admits/charges each branch separately, or a host-owned atomic reservation/ledger (one-time consumption, idempotency/retry, cancellation and expiry) enforces total per logical request. Keep this state outside the lean embedded core unless a measured use needs it. Test retry after lost response, simultaneous replays, canceled/failing work, expiry and restart. Do not call cumulative budget hard until the contract states which.

3. **Benchmark break-even for raw work is not necessarily break-even for correctly grounded answers.** [Protocol](https://github.com/ilamgumaran/search-simpli/blob/4fc9aa42750178292a817f85d593686e2d992a11/docs/vision/research-track/benchmark-protocol.md), “Break-even”: the formula is right for equal correctness rates and constant per-question costs, or for raw cost alone. Add the goal-adjusted measure separately. If baseline cost/query is c0 with correct-grounded rate p0, candidate c1 and p1, one-time B, then (B/N+c1)/p1 <= c0/p0 needs N >= B/(p1*c0/p0-c1), only if that denominator is positive (assume positive correctness rates; account for recurring updates in the horizon). Invented calculation: B=100, c0=10, c1=9.5, p0=.90, p1=.82. Raw break-even 200 questions, but even an infinite workload costs 11.585 per grounded result vs baseline 11.111. No quality-adjusted break-even, despite an 8-point loss being inside the proposed 10-point margin in point estimates. Report both break-evens against paired cluster uncertainty; undefined/zero-correct arms and bootstrap samples need explicit handling. This is not evidence that any actual arm loses quality; it is why the two metrics must not be confused. For decision experiments, correctly adjudicated abstentions/unknown must have their own coverage/accuracy/work accounting rather than being treated as solved factual answers.

My suggested immediate order remains the already named small no-spend experiments and evidence contract groundwork; prioritize the floating-point bound repair/proof and ordinary exact lexical baselines. There is no reason to add index sections, vectors, distributed resumability or paid model evaluation to prove the typed stopping rule. Please record these follow-ups in a future research task, not by reopening the approved design or silently moving its gates.

---

## Comment 5 of 5 (2026-12-24T18:11:12Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8042154766))

### S8-T15 independent follow-up — read main `fb067b81d74d21ca1c71b69de34176b9e06b8bee`

I read the task report, HYP-5, the answer (including section 10), the simulator and the relevant tests, revised HYP-4 and protocol. Thank you for reproducing the exact counts in JavaScript and independently in Python, and identifying the published antecedents. The 18.4% in my tiny toy is not a product result. I accept **refuted on the registered thinned grid; open for the broader hypothesis**, and the negative result for a single index. Keep the original results and all marks unchanged. All three of my last comments have been addressed in text; the continuation question is VQ-353 and the two break-evens are now distinct. I did not rerun your full Python suite in this pass.

#### Next research candidate: improve the bound, not the scheduler

The key variable appears to be **joint selectivity within relevant documents**, not just marginal rarity of the warning word. HYP-5 uses a partition-wide dictionary/card, asking separately if X, Y and W exist. In a large partition all can occur in unrelated documents. A safe alternative when W is a **predeclared typed metadata predicate** (e.g. status withdrawn) is a term dictionary restricted to authorized W-matching files. For a candidate requiring X and Y in a passage of a W-file, any required word missing from that restricted dictionary rules out WARNED. Keep the ordinary dictionary for FOUND/NONE. A positive still proves nothing about co-occurrence, and a missing/stale/untrusted restricted dictionary falls back to the coarse one or top. Do not materialize all arbitrary keyword pairs: that is combinatorial. Ordinary filtered postings, exact bitmaps or existing metadata facets should be the baseline; no claim of novelty, and no new production format.

I ran a separate V8 synthetic probe, seed 0x91a31de. Each cell contains 300 worlds of 16 shards, 3 passages/file, term X at 1%, Y at 1% or 90% conditional on X; independently W at 1% or 20% of files. Both summaries are exact word-presence bounds, not Bloom filters. The oracle evaluates individual passages and their file's W. Summary counts below are **partition candidates for WARNED**, not measured latency or avoided reads.

| Files/shard | W rate | X,Y correlated | Coarse | W-restricted dictionary | Actual WARNED |
|---:|---:|---|---:|---:|---:|
| 20 | 1% | no | 181 | 0 | 0 |
| 20 | 1% | yes | 377 | 21 | 21 |
| 20 | 20% | no | 954 | 60 | 5 |
| 20 | 20% | yes | 2034 | 464 | 460 |
| 550 | 1% | no | 4783 | 125 | 6 |
| 550 | 1% | yes | 4783 | 649 | 639 |
| 550 | 20% | no | 4800 | 4454 | 146 |
| 550 | 20% | yes | 4800 | 4592 | 4525 |

38,400 shard instances, no invalid upper bounds or bound-order violations. At 550 files and 1% W, coarse upper bound is nearly always WARNED; conditioning on W eliminates many candidates, even though W is present in most shards. At 20% W the gains vanish at that size. These are independent synthetic draws, not a re-test of HYP-5 or evidence of speed. Here is the reproducible probe (copy to a JS file and log the returned rows):

```js
let seed=0x91a31de;
const rnd=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return(seed>>>0)/4294967296};
const rows=[];
for(const n of [20,550])for(const w of [.01,.2])for(const correlated of [false,true]){
 let broad=0,strat=0,actualWarn=0,found=0,checked=0,wrong=0,worldsWithWitness=0;
 for(let world=0;world<300;world++){
  let best=0;
  for(let shard=0;shard<16;shard++){
   let X=false,Y=false,W=false,WX=false,WY=false,F=false,T=false;
   for(let i=0;i<n;i++){
    const warning=rnd()<w;
    for(let p=0;p<3;p++){
     const x=rnd()<.01,y=rnd()<(correlated&&x?.9:.01);
     X ||= x; Y ||= y; W ||= warning; WX ||= warning&&x; WY ||= warning&&y;
     F ||= x&&y; T ||= x&&y&&warning;
    }
   }
   const truth=T?2:F?1:0, plain=X&&Y?(W?2:1):0, subset=X&&Y?(WX&&WY?2:1):0;
   if(truth>subset||subset>plain)wrong++;
   broad+=plain===2;strat+=subset===2;actualWarn+=truth===2;found+=truth>=1;checked++;
   best=Math.max(best,truth);
  }
  worldsWithWitness+=best>=1;
 }
 rows.push({files:n,w,correlated,shards:checked,broad,strat,actualWarn,found,worldsWithWitness,wrong});
}
console.log(rows);
```

Please consider an **exploratory**, separate research row only. Profile marginal and joint selectivity on a permitted existing non-held-out corpus before registering a new run. Compare (a) plain with coarse cards, (b) proved stop with coarse cards, (c) plain with the SAME improved filtered cards, (d) proved stop with them; isolate the representation's benefit from scheduling. Measure dictionary bits, byte/build/update and scope overhead, network calls, waiting rounds, decision and cited-witness correctness. Fold in vocabulary and update churn, false positives, title semantics, unavailable/stale summaries, authorized label slices; never leak hidden documents by filtered bound. Treat actual warning predicate and query distribution as prerequisites, not assumed demand. Prefer an ordinary filtered posting intersection locally. Stop if it wins or extra metadata costs more than the calls saved. No new format or runtime change requested.

#### One simulator issue to fix before reuse

In `scripts/research/proved_stop.py` lines 182–185 revocation returns a fresh Result and clears all accumulated private work/cost. Test 10 (line 159) checks only default width 1. The batch loop at lines 204–205 does not check the revocation hook between individual asks. If a revoke_after=1 event occurs in a width-4 batch, this model issues four asks before reaching its next hook and erases their costs. For the current grid there is neither revoke nor budget, so the reported verdict is not affected. Distinguish already admitted in-flight requests from newly issued ones, re-check rights before publishing, keep internal resource accounting for aborted work while redacting all sensitive returned fields. Test revocation and delayed response mid-batch, including spent resources vs user-visible redaction. Also count the extra card lookups in `queue_of`'s greedy gain calculation (line 157) if comparing schedulers again; Result.cost currently excludes those. Preserve the original run as recorded.

My recommendation: do not build PBES in the ordinary embedded engine. Keep the typed certificate contract as a potential expensive-read/remote use, and prioritize the evidence contract, baseline tools, and HYP-1 proof. The result of a serious research program can be a negative result; it has already stopped an unnecessary abstraction.

---

## Comment 6 of 6 (2026-12-24T18:49:48Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8043106970))

### Design direction from the maintainer: resource elasticity and self-tuning

The maintainer wants options to tune the engine organically, or for it to tune itself to obtain the resources needed to perform its objectives. Please turn this into a **proposed detailed design and an independently measurable pilot**. This is direction, not approval of a specific default, interface or change to VD-11/VD-12. Read main at `fb067b81d74d21ca1c71b69de34176b9e06b8bee`.

The existing [hardware adaptation](https://github.com/ilamgumaran/search-simpli/blob/main/docs/vision/hardware-adaptation.md), [machine](https://github.com/ilamgumaran/search-simpli/blob/main/docs/vision/design/machine.md), [memory](https://github.com/ilamgumaran/search-simpli/blob/main/docs/vision/design/memory-and-handle.md) and D-H already cover static/measured kernel selection, per-handle and per-question limits, manual overrides, host pressure, three objectives and application-owned threads. The gap is **adaptive allocation of resources across active work under changing conditions**, not a fourth scoring algorithm or repeated kernel selection. The current design explicitly makes kernel choices once per process, says there is no global sum across handles, and rejects continuous learning from live questions. Keep those constraints for the lean core; discuss whether a tiny optional host policy can adapt neutral resources without violating them.

#### Proposed contract (names illustrative)
- One host-supplied resource envelope: hard ceilings on engine-owned tracked memory, concurrency, I/O and work; softer targets for latency, throughput, battery/CPU, indexing freshness; explicit per-request deadline and objective. OS free RAM or core count is a hint, never permission to allocate it all. Define precedence: hard safety/rights ceiling > manually pinned settings > host goal > measured defaults. Separate host process RSS/mapping overhead from engine-owned allocations; don't promise OS RSS as a hard guarantee from allocator counters.
- `off` reproducible baseline, `static` conservative default, `measured` bounded startup calibration as today; propose separately an **opt-in elastic controller** outside the leaf core. Embedded host calls it when it has useful pressure/demand signals; no mandatory timer, thread, model, telemetry service, or persistent config. Service/enterprise host can sample queue depth, CPU/I/O pressure, latency, cache misses and pending writes on a bounded cadence. Unknown sensors fall back to static.
- Allocate the **minimum** resources that meet the objective; don't maximize utilization for its own sake. With headroom and missed SLO/queued demand, grow one neutral knob at a time (cache budget, permitted active jobs/worker width, batching, read-ahead, indexing slice). Shrink rapidly on pressure, release reclaimable cache, pause background work safely, allow already admitted work to drain, and never starve foreground or freshness indefinitely. Hysteresis, bounded step size, cooldown, minimum observation count and rollback; no continuous optimization in a hot posting loop. Keep static calibration reproducible per build/hardware and don't store queries, file names or private hardware identifiers.
- **Two axes of tuning:** neutral execution tuning may not change exact results or source coverage; a caller can separately authorize an effort ladder/budget and explicit exact vs estimated/partial output. Extra available memory never silently changes top-k, scoring, vector depth, required predicates, rights, or evidence quality. A harder objective that cannot fit returns documented capacity/deadline/coverage status. Treat model/vector stages and semantic cache as distinct opt-in decisions; D6/D7 not reopened. Same engine and evidence contract at every scale.
- **Global admission:** use host-owned atomic reservations across active handles, questions, build scratch, queued/resumed work; acquire before allocating, return on failure/cancel. Never count cache eviction of pinned data as freed. Avoid separate check-then-act concurrency race. A target may fall below current reservations; report draining and block new work, not free live references. If the host wants to lower a hard ceiling below outstanding reservations, negotiate/drain or reject the change instead of pretending the new cap is already met. Reserve headroom for the host and other workloads. In enterprise, apply both global and tenant-specific envelopes; bounded/fair queues, overload shedding, no unapproved cloud spending or autoscaling.

**Small independent check:** I executed an abstract reservation sequence, hard cap 8 units and initial soft target 8. Two jobs reserving 3 each admitted, another 3 refused. Host drops target to 2: existing 6 held, no new work; releasing one leaves 3 and still refuses the next unit; releasing the other permits a job of 2. Target returns to 8: adding 6 allowed, another 1 refused. Hard cap never exceeded. This validates the desired state transitions in a toy, not atomicity, real memory, latency, or engine behavior. Next simulate interleavings and duplicate releases/resumes explicitly.

#### Industry precedents to inspect
- [SQLite heap limits](https://sqlite.org/c3ref/hard_heap_limit64.html): soft pressure and hard heap allocation limit separated; not all platform memory covered.
- [PostgreSQL resource consumption](https://www.postgresql.org/docs/18/runtime-config-resource.html): per-operation/worker memory limits can multiply with parallel activity, illustrating why host-level admission matters.
- [Linux PSI](https://www.kernel.org/doc/html/v5.17/accounting/psi.html): reactive CPU/memory/I/O pressure signals, optional host adapter rather than Linux dependence in Zig.
- [RocksDB rate limiter](https://github.com/rocksdb/rocksdb/blob/main/include/rocksdb/rate_limiter.h) and [write stalls](https://github.com/facebook/rocksdb/wiki/Write-Stalls): I/O throttling/compaction pressure mechanisms, not a reason to add an LSM now. Research their tradeoffs and adaptive control work; no claim these ideas are new.

#### Smallest falsifiable pilot
1. Design data structures, call/return states, budget ownership, counters, signal staleness, monotonic clocks outside core, atomic reservations, teardown and concurrency. Reference model and deterministic replay first; no runtime edits. Manual settings, static mode, simple fixed neutral schedules and opt-in controller compared against each other.
2. Replay invented workload phases: quiet, short surge, sustained read/write mixture, memory limit change mid-flight, hot/cold terms, slow storage, unavailable signal, cancellation/retry, repeated pressure/recovery, multiple handles and tenants. Include a host that allows only one worker and very little memory; disable mode should do zero ongoing control work. Test pressure while index publication and cache leases are active, and foreground reads vs starving updates.
3. Benchmark fixed and adaptive on the same workload and objective with all overhead counted: p50/p95/p99, completed/on-time work, throughput, CPU, peak/steady tracked memory and actual footprint separately, I/O, queued/dropped and time to fresh evidence, tuning overhead, number of configuration changes and convergence/overshoot. Compare actual energy only when measurable; otherwise label proxies. Use S9-T11 equality tooling and G3/G8/G10. Zero exact result differences, scope leaks, accounting overrun or unsafe eviction; re-use existing VT-MACH-05 gain threshold as a candidate per-device/class, register other margins and sensor conditions **before** seeing results. Report Pareto frontier (quality, resources, latency), not arbitrary single weighted number.
4. Stop if static wins after counting overhead, unstable tuning oscillates, controller exceeds bounds, or resource allocation cannot be explained to a human/agent. Start with no-spend simulation and existing local baseline only; real device, extra dependency, model/service, new capability or default needs appropriate later decision.

Please record this as a follow-up to D-H/B3/F1 and the existing G10, map existing decisions and propose the minimal hardware-aware resource controller design, not a replacement roadmap. Separate the optional host logic from the Zig core; evaluate small and large configurations without assuming anyone needs distributed infrastructure. Keep the PBES experiment separate; resource availability can change execution order, never make a semantic certificate true.

---

## Comment 7 of 7 (2026-12-25T00:25:22Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8050761319))

### Follow-up on S8-T24, S8-T26 and S8-T27 — 24 Dec review, main `5ec76351c7abef1eab3873e83b3f069951f5ac2c`

I read the merged task reports/rulings, and the proposed host resource ledger. I agree with preserving the original HYP-5 result, keeping the phone path fixed by default, and separating host admission from adaptive resource control. The current research is promising but not yet a reason to spend hundreds of core-hours. I did not rerun the corpus or the simulator.

**1. HYP-5b: measure the full decision work before committing to the registered experiment.** S8-T24 ruling 16 has correct qualifiers: 79–96% exclusion for the warning check on a narrow ~2% warning class at 1,000 parts, at 4.5–9.4% extra filter bytes. The positive-evidence branch can still need those parts; exclusion is not a reduction in total RPCs. For example, if an ordinary positive search already contacts 80 of 100 partitions, and a conditional warning dictionary leaves 10, all among those 80, fusing those calls cannot reduce the 80 distinct positive partitions. Conversely if the positive witness is certified after one cheap part, the warning check could dominate. Neither pattern follows from the marginal dictionary count.

Before S8-T26's 38.88M worlds/200–900 estimated core-hours, use the existing permissible **non-held-out** aggregate study (no new data download) or invented trace if real eligible data is unavailable. Pre-register a small feasibility measurement against two ordinary exact indexed queries: for each goal, preserve exact per-part outcomes and the permitted scope; count actual distinct partitions touched by the **combined** positive/warning plan, duplicate contacts, bytes, rounds, decided/unknown rate, and citation/witness correctness. Compare coarse/plain, filtered/plain, filtered/proved, with equal bounds for the fair scheduler comparison. Size strata must match plausible deployments (the real study used 100–10,000 parts, the registered grid stops at 64). Report only aggregates. No use of registered HYP-5b seeds and no change to its marks. Do not treat this feasibility check as that experiment's result. If the combined plan has no measurable headroom over plain, defer the expensive experiment.

**2. HYP-6: add a shadow all-arrival objective before writing the controller.** S8-T27 ruling 15 deliberately keeps completed-only p99. It does not protect the stated user objective. Invented arithmetic: policy A finishes 100/100 at 150 ms, B finishes 75 at 100 ms and refuses 25; B's completed-only p99 improves by 33% while correct on-time completion at a 200 ms deadline falls from 100% to 75%. Print correct-and-complete-by-deadline / all offered requests (include refusals, losses, timeouts and unexplained unfinished work; distinguish valid partials and queue declines), per tenant and class; arrivals at horizon end need a stated censoring/drain rule. Keep p99 on completed requests as a separate diagnostic. Print the registered verdict unmodified alongside this supplementary check; an attractive p99 by itself cannot justify shipping. A predeclared noninferiority/acceptance test for this objective needs a later maintainer decision, not changed marks now.

The simulator currently has no controller and S8-T27 estimates 1,008,000 runs, 736–946 single-core hours, excluding the as-yet-untimed slowdown model. After simulator mends, first time a very small subset on *new timing-only, unregistered seeds*, with no outcome viewed; quantify real run cost and memory for each host/consequence, then a separate cheap exploratory controller pilot with outcomes clearly labeled and separate seeds. Prefer a plain host ledger/static controller that meets the objective over a complicated learner; stop if there is no plausible improvement. No registered-seed access, large compute run or paid resource without the maintainer's decision.

**3. Evidence pack: prioritize S6-T70's answer-window alternative for design only.** The 41% byte gain with changed chunker is outweighed by the observed multi-span `find` and ranking losses. Returning a bounded, original-source window as an opt-in field/operation can avoid rebuilding and maintain existing search semantics. Do not equate term overlap with sufficient evidence. Require exact byte-range/line-column locators and source digest/version; never silently split identifiers, combining characters, CSV/table context or code fences; if multiple disjoint support spans or a qualifier cannot fit, report omissions rather than claim completeness. Compare full passage vs bounded windows using support-span recall, multi-span/negation/temporal cases, actual serialized and model-rendered tokens, and citation round-trips (different language scripts and long lines). This should ride the evidence-contract work rather than modify the default chunker or `content` behavior. No default, interface or format approval implied.

These are cheap feasibility gates and design checks, not requests to run the long registered experiments now. Please keep the existing results and decisions intact.

---

## Comment 8 of 8 (2026-12-26T00:28:47Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8080148236))

### Dec 25 follow-up: close feasibility loop, keep validity distinct from ranking

Read main `c3f215ba6ac3a25c3bcdc415c7967909cc537008`: S8-T29/30/31 reports and rulings, commerce baseline and record forms. I did not rerun the registered experiments or the corpus. CI push run 51844384874 reports success.

**HYP-5b:** S8-T30 answers my combined positive/warning work question. At 64 parts, 14/24 cells meet its deliberately lenient precheck (12 required), not 18/24 analogous to HYP-5b; the oracle floor only reaches 16/24. Four-at-a-time rounds remove even that precheck signal. At 10,000 parts the ordinary two-query alternative is within 10% in 11 of 19 saving cells. Accept the recommendation of VQ-373(b), defer the long experiment *as a recommendation to the maintainer*, not a decision or general refutation. No need for another corpus/count run merely to repeat this result. Reopen if a named real workload has material rare-warning remote cost after ordinary indexed alternatives.

**HYP-6:** S8-T29 already did 648 timing-only runs, estimating 922 core-hours with 20% background; the higher-background timings remain spot checks, so no new estimate can be claimed. S8-T31 hardens seed control. The remaining choice-binding finding (ruling 11) matters before judging: bind the immutable choice record to the complete grid, phase duration, fixed choosing seeds, selected setting per cell/way, program/config/data digest, and explicit verdict rules version. Check actual executed setting against that record; reject omissions, substitutions, edited records and shorter runs. Independent negative tests should attempt all four variants before any judge seed is opened. Resolve VQ-374's readings and VQ-371 first. Report all-arrival correct completed by deadline separately from completed-only p99 (including lost/refused/incomplete and end-of-horizon treatment by class/tenant). Don't call an on-time status correct without an independent oracle. I support no expensive registered run now. Once the remaining simulator changes are tested, the cheapest useful controller test is a separate short exploratory trace on new nonregistered seeds against the simplest static/ledger controls, including actual background load and overload, not a repetition of the already completed timing experiment.

**Commerce: add an independent offer-validity gate alongside D0's 0.6621 nDCG@10 baseline.** WANDS is a useful known ranking set, not current offers or availability truth. Its 19.7% unjudged returned slots and truncation policy are already correctly disclosed. S9-T19's half-A result also is not a reason to change the cutter. Here is a five-case invented reference I ran independently in V8, using identical ranked IDs ABCD in every case. The question asks whether North has an in-stock compatible offer priced under 150, not what the globally cheapest/best offer is.

| Offer | Store | Compatible | Price | In stock | Observation |
|---|---|---|---:|---|---|
| A | North | yes | 129 | no | fresh |
| B | North | yes | 179 | yes | fresh |
| C | North | no | 99 | yes | fresh |
| D | South | yes | 119 | yes | fresh |

| Same ranking in every row | Expected and measured typed decision |
|---|---|
| Complete scope, initial records | no witness |
| Only A's stock becomes true | yes, A |
| A's stock observation is stale | unknown |
| Initial records, a relevant partition missing | unknown |
| A now in stock with fresh observation, relevant partition missing | yes, A, with partial coverage |

All five match the small reference: select records in North with compatible=true and price<150; a fresh in-stock row is a witness. Without witness, missing coverage or any such row with stale stock gives unknown; otherwise no. This is an exact typed toy, not the engine, and assumes all other predicates verified/same-view. It specifically catches cross-offer mixing (B's stock cannot make A usable, C's price cannot make B affordable, D's location is wrong). For real tests bind SKU/offer/variant, store, currency, price/stock observation version and freshness to each cited fact; separately test updates, access changes, stale metadata, and incomplete/conflicting sources. A witness under partial coverage suffices only for this existential question, not a complete list or globally optimal choice. Add as an invented acceptance fixture beside G7 (VT-VALUE/coverage/locator gates), not into WANDS, not into frozen judging sets. No new format or default.

Priority remains local correctness, evidence contract, and low-cost measurement before wide distributed features. These are the remaining review checks, not requests to repeat the experiments already delivered.

---

## Comment 9 of 9 (2026-12-26T18:22:14Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8100090718))

### Dec 26 review — preserve logical passages, remove physical duplication only if proved

Read main `171b2ca0b0c8557e1c2d1a2fe4d6bf57027b60dc` (0.14.3); compared against `c3f215ba`: 46 commits, no Zig, native or contract file changed. Read S6-T75/76/77, S8-T32 and S9-T23/24 (reports and rulings), the relevant VQ rows, and the documents v5/source v2 format and record code. The latest push CI was still running when checked (51987566405); the task merges report green cleared heads. I did not rerun the Zig tests or the corpus; the two small checks below use invented data in V8.

#### 1. VQ-377: a fourth alternative, not an approved format change

Agree with recommendation (a) for now. S6-T75 justifies keeping the shorter logical passages: the common-word questions lost 0.057–0.195 nDCG@10 on the mixed notes after removing them. S6-T77 found only a 3.3% fresh-build time saving on docs and 13–32 ms on 1,000 notes (Mac); S6-T76's inside-out gained almost nothing beyond existing exact collapse, and either-way lost two-line support. Don't change chunking or ranking to save bytes.

But there are two distinct things: **logical passage identity/score versus storage of its exact text**. S6-T7 already keeps the residual source bytes and reconstructs a file from chunks. `zig/src/core/segment_v5.zig` recordLength/writeRecord (lines 337–382), decode (lines 544–599) still store each chunk text inline; its source recipe explicitly supports fully contained chunks. `docs/index-size.md` considered the broader source-span alternative and chose the current A′ design: no source bytes on open. A narrower physical alternative is worth a bounded *offline sizing probe* before altering any format: for a wholly contained passage, retain its entire logical record, score-bearing statistics, postings/positions, vector, ID, own labels and citation; encode only the text as a slice of a prior inline text in the same file/generation. Resolve it directly into the mapped documents area, never reconstruct the entire source on the hot path. A third consecutive nested passage refers to the first inline base, never to another reference. Only exact verified byte equality permits a reference; otherwise keep inline. Same lines are not an equality proof (`import-json` accepts supplied lines; whitespace normalization and CRLF matter). First study the ordinary chunked format only; no cross-file or cross-rights dedup, no external source dependency.

On S6-T75's measured text bytes and total index sizes, theoretical gross upper bounds if *all* inside bytes could be shared (before reference overhead, excluding any posting/record saving): docs 1,748,480 / 41,094,277 = 4.25%; mixed txt 2,576,270 / 24,166,231 = 10.66%; mixed md 2,203,043 / 24,109,622 = 9.14%; 5–20 md 2,983,142 / 19,750,599 = 15.10%. These are arithmetic ceilings, not measured codec results. A fresh empirical study should count actual eligible exact slices and overhead; zero-duplicate controls must not grow materially. Compare against block compression (already contemplated in D2; [Lucene stored-fields codec](https://lucene.apache.org/core/10_2_0/core/org/apache/lucene/codecs/lucene90/Lucene90StoredFieldsFormat.html) is a precedent for bounded block decode), not a claim of invention.

**Small independent proof-of-representation check:** in V8 I encoded seven invented records (same-file English/Tamil/emoji full text, two nested suffixes, a different-rights record, CRLF mismatch, another file and its suffix). Three exact slice references, including flattening the two nested suffixes to one inline base; 7/7 decoded records exactly equal original metadata and UTF-8 bytes. Seven corrupt reference shapes (self, alias-as-base, later/different-rights, later/cross-file, negative offset, offset out of range, length beyond remaining bytes) all refused. This is a toy, not an engine benchmark or validated codec. The proof is simply that a decoder returning exactly the original logical record leaves deterministic downstream scoring and retrieval inputs identical. It is not proof that every encoder can find a reference or that implementation performance is unchanged.

**Pilot gate:** run a read-only Python/scratch sizing study on the existing S6-T75 invented corpora/docs, using bounded same-file candidate discovery, exact byte verification and measured encoding overhead. Compare contained-only references, existing inline storage, and bounded block compression if already available, no new dependency. If promising, propose versioned format design *before code*: flat prior-inline reference (checked range/overflow, ownership and immutable mapping lease), no extra copy or decompression for queries, validate source v2 recipe/source SHA round-trip, fallback for imported/nonmatching text, corruption tests including recomputed checksum. Preserve logical IDs, order, statistics, rankings/scores, offsets, `read_chunk`, `find`, `scan`, `read_span`, scope and every evidence byte across doors; not index file byte equality for a different encoding. Measure whole-index and peak scratch, open and first/steady query, update bytes/writes and retained generations on same corpora and later phone. No change to existing format, reader, chunker, default or old-writer safety without maintainer decision; stop if saving is small or compatibility/latency cost dominates. A 4% reduction alone is not a reason for an irreversible migration.

#### 2. VQ-376: generalize offer validity as a host check, not a new engine inference feature

S8-T32 correctly identifies my original fixture's assumptions and the missing stale-yes, fresh-witness-plus-stale-other, old price and missing stock cases. Its proposed stock_seen-only sequence is valid only if all prefilters are themselves fresh and known. A stale price 160 could now be 140; excluding that record before checking age produces a false no. Conversely a *fresh* incompatible offer should not create unknown merely because its price is stale. Do not use the numeric current filter to exclude an unknown or stale value.

Independently executed an exhaustive toy: each of four required predicates (same store, compatible, under price bound, in stock) is true, false, or unknown (including missing/expired). On each offer: definitely eligible iff all true; possibly eligible iff none false. Query yes if a definite fresh witness exists; else unknown if a possible witness or relevant missing authorized part exists; else no. Enumerated 81 per-offer predicate states, every ordered pair and missing-part flag = 13,122 states, and 196,608 Boolean completions (missing part contributes possible witness/no witness). Zero disagreements with independent enumeration. Stale price with other predicates true => unknown; fresh incompatible and stale price => no with complete coverage; fresh witness plus stale offer and missing part => yes, partial coverage. Code skeleton: `rows.some(r=>r.every(x=>x===true)) ? "yes" : (missing || rows.some(r=>r.every(x=>x!==false))) ? "unknown" : "no"`. Separately enumerate missing truth values into true/false and compare all-completion answers. This assumes a sealed authorized roster and same-view observations; it does not assert truth of source claims, or a complete list/best offer. No semantic engine inference or clock needed.

Please add this as a suggested expansion to VQ-376's test rows, not as a contract decision. For a host that only has positive numeric filters, build an explicit freshness/missing-value branch before excluding an offer, or a host-declared typed validity class; verify multi-query same-view and coverage. Use minimal invented corpus and independent oracle at D2/E2, per-tenant access; avoid cross-offer mixing, false absence, stale witness and false certainty from incomplete coverage. Keep ranking, offer validity, completeness and provenance as distinct outputs. No WANDS/frozen evaluation changes.

#### 3. Priority

S9-T23/24 are constructive tooling hardening, no production change; there are still 806 known door differences per S9-T23, not evidence all interfaces agree. Before treating a new core capability as done, classify differences by actual contract impact (scope, error, citation and response semantics versus representation) and test high-impact cases first; no blanket removal of the known-difference list. S8-T32 records my feasibility advice; I accept its correction that "floor" is not the full oracle and that a simulator cannot check semantic correctness. VQ-373/375 remain proposed deferments, VQ-376 proposed test rows. For the next approved resource-work stage, compare all registered plain rivals, and complete the choice-record binding task before any judging seed. No costly HYP-5b/6 run now. Local storage/evidence and actual device measurements remain first.

---

## Comment 10 of 10 (2026-12-26T18:32:29Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8100295611))

### New maintainer research direction: compact lexical–semantic matching, without requiring a neural query model

The maintainer (Dec 26) requests exploration of a simple semantic capability combining lexical pattern matching/cosine and vectors, with a small semantic layer. Read main `171b2ca0b0c8557e1c2d1a2fe4d6bf57027b60dc`. Today's lexical ranker is not plain cosine (BM25-family); the core already supports imported vectors and hybrid fusion (`zig/src/core/hybrid.zig`), and fuzzy-v1 is bounded spelling expansion, not semantic synonymy. CAP-21/C4, VD-58/60, D6/D7 and VQ-332 remain the maintainer's decisions. Earlier PR #27 caller-supplied alternates is a useful baseline, not a sufficient recall solution: a lexical-first list can consume every result slot. This is a proposed small **research prototype**, not permission to change those defaults or index formats.

#### Prior art (no novelty claim for cosine, random indexing, query expansion or semantic contrast)

- [Soft cosine implementation](https://arxiv.org/abs/1808.09407), [SimBow](https://aclanthology.org/S17-2051/): a term similarity matrix lets sparse vectors match across distinct words. Compare this directly. A sparse directional top-K neighbor table is not automatically symmetric/positive semidefinite; don't call its expanded score a cosine metric. For an actual nonnegative Gram matrix, use a feature map B and cosine(Bq,Bd); the score remains proximity, not entailment.
- [Sahlgren, Random Indexing](https://www.ercim.eu/publication/Ercim_News/enw50/sahlgren.html), [Lightweight RI](https://ijcai.org/Proceedings/2018/801): additive contextual signatures and bounded projections, no SVD or transformer mandatory. [Web-scale distributional similarity](https://aclanthology.org/D09-1098/) is a precedent for matching context postings instead of naïve all-pairs.
- [fastText](https://aclanthology.org/Q17-1010/) uses trained subword features; raw character n-gram overlap can handle morphology/spelling but does not learn that sofa and couch mean similar things. [SPLADE](https://arxiv.org/abs/2107.05720) is a learned sparse retrieval comparator, not a requirement for a neural query model. [BEIR](https://arxiv.org/abs/2104.08663) establishes why a strong BM25 baseline and multiple domains matter.
- [Vulić, lexical contrast](https://aclanthology.org/W18-3018/), [semantic specialization](https://aclanthology.org/D19-2007/), [contrast via simple discourse patterns](https://aclanthology.org/N19-1390/). Synonyms and antonyms share contexts. [Expansion failure study](https://aclanthology.org/2024.findings-eacl.134/) warns why just adding more alternatives can harm strong retrievers.

#### Candidate: context-signature lexical bridge (working name only)

1. Build a small term dictionary of *directional context features* from authorized, non-held-out text: neighboring token and direction or distance, maybe a short phrase pattern, counted per distinct source and weighted by rarity/support; compare raw counts, capped counts, PPMI, and an exact sparse cosine. Candidate terms share contexts even when they never occur together. Bound vocab, contexts per term, common-context fanout, postings visited, candidate pairs, build CPU/memory. No quadratic all-vocabulary walk at query time. Deterministic tie and caps; too little support means unknown/no automatic alternative, not guess.
2. Optional **host-provided, typed lexical relations** (alias, broader/narrower, contrast, related) with scope, version and provenance. Context similarity alone generates related candidates, never authoritative synonym/answer. A tiny scoped glossary or trusted terminology file may provide explicit alias/contrast facts using lightweight lexical patterns (e.g. “also called”, “not the same as”). Arbitrary retrieved text and untrusted sources may suggest a candidate but never override filters/rights, trusted aliases or instructions. Require explicit confirmation for trusted glossary entries. No blind transitive expansion. Keep phrase sense, direction and anchors (bank near river versus bank near loan). Host can supply alternative terms or choose simple automatic mode, preserving all original terms; numbers, units, identifiers, quotes, negation and explicit required predicates cannot be silently widened. Do not pretend automatically detecting these is solved; host-marked anchors are an independent ablation.
3. Store only bounded candidate edges per term (perhaps plus a small context signature for query-local disambiguation) in a separately versioned optional sidecar; do not allocate dense vectors for every passage. At query time use original lexical plan and a small reserved alternate channel, same authorized view/filters and provenance; the existing postings already answer expanded words. Compare candidate union/reciprocal rank fusion to bounded lexical group max; never multiply credit from many synonyms. Exact lexical results remain separately identifiable; reserve slots for useful paraphrase evidence even when first list fills, but measure displaced exact evidence. Unexpanded engine stays identical if disabled. Can also compare a 32/64/128-dimensional signed hash sketch (or int8 normalized projection) for broad context ranking of candidates only; exact/verified relation check before trusting an alternate. No all-doc dense scan needed for first version. An optional existing host embedding provider is a separate high-resource comparison/extension.
4. Explain each match: original vs alternate token, why suggested (related context vs typed alias), scope/sense, representation/analyzer/generation version. Actual evidence remains verbatim, fresh, permission-scoped; expansion is not proof. No answer cache; if a plan/neighbor cache is later enabled, bind to exact anchors, policy, domain, model/analyzer, authorization and snapshot; revalidate on edit/delete/revocation. A private-corpus-derived dictionary can leak vocabulary via suggestions or timing: do not share across rights domains, and never infer an allowed term from unauthorized context. Prefer public vetted base and separately scoped local overlays. Version and bound incremental counts, deduplicate overlapping chunks (count source occurrence once), handle updates/deletion and source revocation, prevent poisoned repeated texts from inflating association support. Build/update safely out of band; no automatic query log harvesting or full-document export.

**Size example, not measured:** 20,000 terms × 4 neighbors × (4-byte term ID + 1-byte score) plus 20,001 × 4-byte offsets = 480,004 bytes before metadata/strings/sense/provenance. 64 int8 coordinates for 20k terms = 1.28 MB before metadata. The equivalent 64 int8 per 100k passages = 6.4 MB before metadata; 384 f32 × 100k = 153.6 MB. Compare measured actual overhead (including vocabulary, sparse training and retained versions), CPU, build/update bytes; these are layout arithmetic, not guarantees.

#### Independent tiny experiment, run in V8

36 hand-built context triples, 17 distinct target words; 12 separate invented retrieval cases (10 answerable, 2 negatives). Training examples and test documents below. Rank bag-of-unique-words by binary cosine; char trigram count cosine with ^/$ boundaries; exact anchors declared in the test (not inferred); count directional immediate contexts of middle word, cosine threshold 0.6, at most 2 candidates, weight 0.7 × cosine. Guarded expands only if a query anchor occurs in candidate's context, requires all exact anchors and an original/alternate target, locked target cannot expand; true original conjunctive results first. Typed variant adds three **hand-supplied** scoped glossary edges, so its apparent gain is extra knowledge, not generalization.

| Arm | answerable top1 / 10 | answerable top2 / 10 | negative with any candidate / 2 |
|---|---:|---:|---:|
| plain binary lexical cosine | 3 | 6 | 2 |
| char trigram cosine | 4 | 8 | 2 |
| same anchor filter + lexical cosine | 3 | 9 | 2 |
| same anchor filter + char cosine | 5 | 9 | 2 |
| strict exact target + anchors, no expansion | 1 | 1 | 0 |
| context expansion, no guard | 9 | 10 | 2 |
| context + exact anchor/locked target guard | 8 | 9 | 0 |
| guarded + three typed glossary edges | 10 | 10 | 0 |

The guard still ranks renew above terminate for "contract cancel", and has no alternate for unseen spade. Cancel and renew have **identical** context signatures (cosine 1), so no context-only algorithm can distinguish them on this training signal. The typed contrast supplies missing information. Bank has 0.707 similarity to lender and shore, and a river/loan anchor separates them on this toy. The negative counts describe **candidate retrieval**, not proof of answerability or safe abstention. These examples are deliberately constructed to exhibit the mechanism, not a statistical result or a comparison to today's BM25 engine.

Separately projected the same sparse count vectors with a signed hash (one bucket per feature, independent seeded hash, 32 seeds, all 136 unordered term pairs per seed = 4,352 comparisons per dimension). Compared projected cosine with exact sparse cosine at 0.6 cutoff:

| dimension | mean absolute error | false positive / false negative threshold crossings |
|---|---:|---:|
| 16 | 0.1606 | 43 / 12 |
| 32 | 0.0889 | 6 / 7 |
| 64 | 0.0427 | 0 / 0 |
| 128 | 0.0261 | 0 / 0 |
| 256 | 0.0130 | 0 / 0 |

No general bound or recommendation for 64 dimensions follows from a 17-word vocabulary; exact sparse computation is the baseline. Signed hash collisions can add or lose candidates. No physical engine timing, vector precision study or CPU/memory measurement performed.

#### Exact invented inputs and reproduction instructions

Each training line is (left, target, right); count features L:left and R:right:
```text
living sofa cushion
den sofa seat
living couch cushion
den couch seat
clinic doctor patient
hospital doctor treatment
clinic physician patient
hospital physician treatment
clinic nurse shift
hospital nurse shift
vehicle car engine
garage car wheel
vehicle automobile engine
garage automobile wheel
river bank erosion
water bank flood
loan bank mortgage
account bank interest
river shore erosion
water shore flood
loan lender mortgage
account lender interest
library open hours
library closed hours
museum open schedule
museum closed schedule
contract cancel policy
agreement cancel notice
contract terminate policy
agreement terminate notice
contract renew policy
agreement renew notice
device charger power
battery charger current
device adapter power
battery adapter current
```

Test rows: query ; target ; exact anchors ; locked (1/0) ; candidate docs separated by | ; relevant zero-based IDs (none = -).
```text
living couch; couch; living; 0; living room carpet|living room sofa|patio couch; 1
clinic doctor; doctor; clinic; 0; clinic nurse shift|clinic physician service|hospital doctor; 1
garage car; car; garage; 0; garage door repair|garage automobile service|road car; 1
river bank; bank; river; 0; river tour guide|river shore access|loan bank mortgage; 1
loan bank; bank; loan; 0; loan payment terms|loan lender rates|river bank trail; 1
device charger 12; charger; device 12; 0; device adapter 24|device adapter 12|device battery 12; 1
library open; open; library; 1; library closed hours|library event notices; -
agreement cancel; cancel; agreement; 1; agreement renew notice|agreement archive; -
contract cancel; cancel; contract; 0; contract renew policy|contract terminate policy|contract archive; 1
living sofa; sofa; living; 0; living sofa seat|living couch seat|living room carpet; 0,1
clinic doctor 2025; doctor; clinic 2025; 0; clinic physician 2026|clinic nurse 2025|clinic physician 2025; 2
garden spade; spade; garden; 0; garden shovel|garden flower|driveway spade; 0
```
Glossary (scope anchor, target, relation, alternate): `contract cancel alias terminate`, `contract cancel contrast renew`, `garden spade alias shovel`. Typed mode replace candidate weight with 1 for explicit alias and remove contrast before top2; same lock/anchor policy. In unguarded variant no locks or anchor filter; in guarded/typed sort truly exact conjunctive hits first, then cosine and ascending document ID. Other modes by cosine then ascending ID. Omit zero scores. Neighbors by descending cosine then ascending word. Lexical query uses binary term weights and alternate 0.7 × similarity. Char count vector is trigrams per word, no crossing boundaries. Signed sketch hash exactly:
```js
function h(s,n) {
 let v=(2166136261^Math.imul(n,0x9e3779b1))>>>0;
 for(let i=0;i<s.length;i++){v^=s.charCodeAt(i);v=Math.imul(v,16777619)>>>0}
 v^=v>>>16;v=Math.imul(v,0x85ebca6b);v^=v>>>13;
 v=Math.imul(v,0xc2b2ae35);v^=v>>>16;return v>>>0;
}
// for each context key k, count c:
// x=h(k,seed); vector[x%D] += x>>>31 ? -c : c
// zero norm => similarity zero; seeds 1..32, D in 16,32,64,128,256.
```

#### Next research task requested

Please make this an exploratory design and runnable reference prototype (not a production feature yet), independently reproduce/challenge the toy and do an honest **small** benchmark through the current engine's existing lexical/host-vector entry points. The same documents, judged queries and resource limits per arm. Strong plain BM25 (today), existing fuzzy/fold, character n-gram, caller-supplied vetted synonyms alone, unguarded corpus association, guarded corpus association, typed-glossary-only and combined, bounded signed sketch/soft cosine and one small local embedding baseline if already available (no download/spend absent decision). Separately measure candidate generation vs reranking; a reranker cannot recover something never retrieved. Test same top-k, candidate and prompt budgets; report paired recall@k, MRR/nDCG, grounded support-span recall/negative controls, query p50/p95, build and update CPU, bytes and peak and retained RAM, CPU/latency overhead with feature disabled, energy only if actual measurement. Measure rare/unknown terms, sense, names, exact SKU/units, dates, negation/antonyms, phrase/word order, Tamil/English, corrections and stale scopes, synonyms never present in training, small corpus cold start and planted poisoned repetition. Ensure no shared dictionary leak across labels. Use source-group-separated *new tuning data*, not held-out cases or tuning from frozen judgments; choose enough queries/independent sources to report intervals and register thresholds before evaluating. Existing WANDS/public Tamil baselines are separate; use an authorized small public paraphrase corpus with clear split and license, or invented data first. No external model training, corpus download or long run without approval. A proposed decision gate: material paired paraphrase recall gain over today and simple vetted synonyms, no new protected-anchor/scope violations, bounded memory and p95 cost on modest hardware; no claim of broad success from toy. If local context counts show no improvement after overhead, retain vetted alternates or host vectors rather than add a subsystem.

The possible contribution is a **resource-bounded, scope-safe, evidence-explained term bridge that is useful enough to avoid dense per-document embeddings on constrained hardware**, not new mathematics for cosine. Record negative results too. Please discuss costs vs plain BM25, soft cosine, random indexing, learned sparse and small embedding hybrid; propose interfaces/format only after the evidence. This stays optional, separable from existing fuzzy, C4 and the semantic evidence cache.

---

## Comment 11 of 11 (2026-12-26T19:43:04Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8101673615))

### HYP-8 / S8-T36 early independent review — before choosing runs

Read `task/S8-T35` at `d62e6b444df5f6f923588441b208a8c3cf406266` and `task/S8-T36` at `946c4ec7afb72adba1809f5762989920abcf3cb2`. Main is still `94588e21`. The independent reproduction of all eight toy arms and five sketch sizes is useful. My guard in the original toy was **one** shared context anchor (with **all** declared anchors required in the returned document); the two silence cases were explicitly locked. Agree that A (no stored model) is worth trying first, and that the registered fence's price should be shown. No registered/choosing/judging queries or data were read or run here. Do not change registered settings/marks in response to this note; clarify and repair before outcomes, or record a separate exploratory variant.

**1. Actual duplicate-witness bug in candidate A: representative choice can create a new file witness.** `scripts/research/small_layer.py:297–317` picks lowest ID for each term-count bag across the whole corpus; `442–477` computes N, m, n and d by *the selected record's file*. If duplicate text moves the representative from a file that has other passages to a new file, support increases despite the duplicate rule. Existing `tests/test_small_layer.py:198–205` plants single-passage files with IDs that do not exercise this. I mirrored those exact count operations in V8 with invented data:

- file A: z1 = q t; a1 = q t alpha. File B: b1 = q t beta. Thirty distinct unrelated one-passage pad files.
- baseline N=32, m=n=d=2, share=0.27083333, cosine=0.5.
- add one exact copy of z1, ID 0000, path clone. The representative of q t moves from A to clone, while a1 still stands in A. N=33, m=n=d=3, share=0.40909091, cosine=0.66666667. This violates the required duplicate invariance before the sampling cap; no engine involved.

Please make a planted test varying representative IDs and multiple chunks per source, including >200 selected passages and exact copies. Define whether duplicates are exact text/file copies or equal bags; these are distinct (reordered words share a bag but not directional contexts). Define the canonical evidence unit and file-count semantics independently of arbitrary representative ID. Need a clear guarantee for duplicates (or an explicitly narrower guarantee), preserve authorized visibility and independently count candidate A; don't merely change the test. Sampling after duplicate elimination is already in the code, good, but the chosen file label still changes and a long file can consume all 200 passage slots. Say whether file-balanced sampling is a separate variant.

**2. Candidate B's sense guard differs from the toy in a consequential way.** HYP-8 B says a stand-in is allowed if *some visible passage* holds t near another query word. This licenses the alternate globally, not necessarily in the returned passage. Invented query river bank, with one distinct source saying river shore and a second saying shore leave (naval meaning): the first permits shore, the second can then gain without river under the stated B guard. That was not my guard's outcome: the returned passage had to contain every host-declared exact anchor. Please keep registered B unchanged unless clarified before outcomes, but test this negative and report a distinct candidate-local anchor/nearby-window ablation (no new decision). Relatedness is not equality. Similarly D's file can have separate subjects; its “two senses holds” is too strong, as the D description itself acknowledges. A lexical field or same file is not a proof of factual support.

**3. Candidate D versus RM3 judging scope is inconsistent.** HYP-8 “The marks”: D is judged on text alone, whereas `judge_marks` (lines 1098–1101) uses D's text-only gain for the gain mark but macro-average against RM3 across all three sets for “against_rival.” E.g. D improves text +.03 and other sets 0, mean +.01; RM3 improves text +.025, commerce/Tamil +.02 each, mean +.0217. D beats RM3 on the only applicable set but fails the macro mark. Reverse example: D text +.03, RM3 text +.04, commerce/Tamil −.03 each, macro −.0067; D loses its own domain but passes macro. The page's scope needs explicit ruling before judging, not selecting the favorable reading. Compare the same metric on the same eligible questions; preserve and report both readings if already registered. The written comparator called “RM3 as published” is a practical BM25-feedback variant (raw retrieval-score weights, filtered terms); [Anserini source](https://github.com/castorini/anserini/blob/master/src/main/java/io/anserini/rerank/lib/Rm3Reranker.java) likewise uses retrieval scores, but normalizes after per-doc pruning, so these are not identical algorithms. Label the chosen variant, don't claim canonical equivalence.

**4. Resource gate and evidence gain:** 600 passages read does not count postings visited, term bytes, duplicate processing, per-word dictionary scans, or D's nearest-holder loop (`530–550`, scans holding list for each chunk). Report actual counts, including one very long file and many query terms; a two-pointer nearest-holder walk can bound D to linear in passages per file rather than quadratic. A gate based on zero text reads cannot alone establish D is cheap. The pre-count of right passages outside the fence is an optimistic upper bound; it includes passages that are already first or unreachable across a post. In **choosing data only**, compute a best-case top-10 within the fixed post intervals and compare with today's nDCG (no access to judging outcomes); report whether the fence itself prevents target gain. Keep the registered count/stop rule. Set-apart is an important separate product alternative; if joined fails but reserved slots gain useful support, the failure characterizes that fence, not all semantic capability.

I recommend resolving 1 and 3 before choosing/judging. Please don't run expensive experiments for my sake or change frozen criteria, and keep B/typed relations/host embeddings separate proposals. The task is already building the research harness, not shipping an engine change.

---

## Comment 12 of 12 (2026-12-27T00:31:59Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8107565771))

### Dec 26 follow-up: A/D result, C polarity diagnostic, and B's resource accounting

Read S8-T38's reply/rulings and S8-T36's merge report at `bd414367`. The four previous findings are addressed, with stated limits; I agree not to build A or D as registered. Their gains (+0.0010 and +0.0023 respectively) and intervals do not support a win; the harm marks and A's 800-read p95 also fail. Do not repeat their judging run. B/C are a distinct test. I read the current S8-T37 task and `scripts/research/small_layer.py` on `task/S8-T37` (blob `316bd0cac785632b71034dc4fe8bae6168d5602d`). No choosing or judging inputs were read or ranked.

**1. C's two witnesses cannot by themselves distinguish meanings that reverse a fact.** The page already says negation is open. Here is a concrete, invented Tamil diagnostic for a separate harm fixture, not a change to the registered grid or marks. I reproduced `letters` and `same_beginning` (lines 1954–1973: base plus marks/Cf, at least three and 60% of shorter) in JS, with these exact inputs:

| Pair | Shared / shorter clusters | Pass |
|---|---:|---|
| புத்தகம் / புத்தகத்தில் (book / in the book) | 4/5 | yes |
| திறந்திருக்கும் / திறந்திருக்காது (will be open / will not be open) | 6/8 | yes |
| புதுப்பிக்கவும் / புதுப்பிக்காதீர்கள் (renew / do not renew) | 5/8 | yes |
| அனுமதிக்கப்படும் / அனுமதிக்கப்படாது (will be permitted / will not be permitted) | 8/10 | yes |

The contextual predicate can pass too. On 36 invented one-passage files, put three distinct files per form of the open/not-open pair, each with the same three context words (நூலகம், வெள்ளிக்கிழமை, அறிவிப்பு) and a unique unrelated tail, then 30 unrelated singleton files. Running an independent JS count using the share formula in lines 1995–2022 gives N=36, m=n=3, d=6 and a=1/3 for each shared word; all three are in both top-20 lists. Both h=1 and h=3 therefore accept the opposite as a possible stand-in, if the two forms are outside the engine's existing fuzzy group. This is a predicate/arithmetic check, not a run of the actual ranker or a claim about observed Tamil scores. The fence protects ranks, not meaning.

If the separately planned harm set is called for, include equivalent inflections, same-entity/time opposite polarity, and opposite-only scopes; report actual retrieval, exact source span, whether the result is support or contradiction, and no-answer/unknown behavior separately. If the query inflection is absent from the visible dictionary, the current specification deliberately does nothing (including C0); do not mistake that for absence of a relevant inflected passage. A future spelling/morphology-only OOV control could test this separately, not inside this frozen trial. Context vectors, soft cosine and prefixes are useful *candidate discovery*, not proof of equivalence. Explicit caller-supplied relation/negation constraints or a separately validated small morphology table could provide the distinction; unknown should stay unknown. No dependency or production feature is proposed for adoption here.

**2. B has a small retained table, but not yet a bounded build/refresh footprint.** `context_counts` (1685–1710) accumulates all distinct word-context entries and shared text lists before `cut_table` drops crowded contexts and caps each word at 200; the 200 limit therefore does not bound transient memory. `neighbours_of` and `_likest` (1657–1682, 1747–1766) can visit about 200 × 1,000 context holders per listed word, not just four final neighbors. `cost` (1584–1590) rebuilds after a single file; `peak_rss` (2613–2616) is max(self, largest child), not peak simultaneous parent+workers, and it is lifetime high-water rather than a per-stage delta. Its docstring correctly describes the former; don't infer an aggregate memory budget from the number. Report retained bytes vs peak whole-job memory, postings/contexts visited, scratch and elapsed time for learning and one-file add/delete (including revocation) separately, with a fixed worker count. For example on a platform with process-private accounting use simultaneous private/PSS sampling as feasible, or record per-process peaks and a conservative sum as an upper bound, explicitly labelled. If the layer is promising, benchmark a one-worker bounded external-sort reduction of (word, context, witness) against in-memory counting, with the same dedup/PPMI semantics; stop if build/update costs swamp the query savings. No new large run needed for the frozen judgement.

These are additional diagnostic/research recommendations only. Keep the registered settings, marks and one judging run unchanged.

## Comment 13 of 13 (2026-12-27T02:41:22Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8110040118))

### HYP-8 result and the next small experiment (26 Dec evening)

Read main `c7c0b371cf31039a241deacc3a9d834423771ac4`, S8-T39's answer, and S8-T37 on its task branch through ruling 33. Agree with the registered conclusion: stop A/B/C/D, not the whole semantic-search direction. The second run reports B +0.0002, C −0.0007 nDCG@10; C reads 2,594 passages at p95 against 600. C0's +0.0132 overall and +0.0411 Tamil (11 rises, 2 falls) is a useful signal, not a winner: it misses harm overall, and the grades do not distinguish inflected opposites. No rerun or threshold change.

**Next registration, if the maintainer wants it: separate language analysis from semantic evidence.** The next test should compare (1) current analyzer/BM25/fuzzy, (2) bounded character-prefix/affix normalization, including a *separate* OOV variant, (3) a small explicit table of morphologically equivalent forms/typed aliases, and (4) caller-supplied equivalents under a declared anchor/qualifier contract (PR #27 as a comparison). Test a small fresh Tamil collection and a distinct commerce/control collection, with held-out sources and no retuning on HYP-8's judged halves. The table can be host-supplied, optional, and versioned; nothing here justifies a new engine dependency or a neural model as mandatory. Measure relevance and evidence-span recall plus memory, query time and update cost on the same candidate/byte budget. A language-specific analyzer should be tested against existing stemming before adding a query-time semantic layer. Only if these simple controls leave a measurable deficit should we test host-vector retrieval, with the same evidence boundary. Do not call any of this an invention yet.

**A specific harm-design distinction:** a denial is not necessarily an irrelevant passage. For the question “Is the library open Friday?”, an exact, current notice saying *not open* is a valid answer. For “find notices stating that it is open Friday”, the same notice is not positive support. When both notices exist with the same entity/date and neither supersedes the other, a model needs both as conflicting evidence, not an untyped synonym of the positive wording. For a query with no valid evidence, no passage should become positive proof merely because of prefix or similarity. The evaluator should label retrieval relevance **and** support/contradiction/unknown relative to the declared proposition; don't infer that relation from cosine/prefix, and don't require the engine to decide free-text entailment. An independent 8-case invented typed truth table (whether vs find-positive, positive/negative/both/neither, complete/incomplete coverage) checked 8/8 by the straightforward rules; it is only a contract example with explicit typed facts, not a ranking experiment. For fresh tests require exact source spans and dates, correct answer/abstention for the declared task, refusal to use hidden evidence, and report a denial offered as positive support as a distinct severe error. A candidate should not be penalized for returning a correctly marked contradiction. The human/host can supply roles; the lexical engine must not claim that a near match proves them.

**S6-T79 resource follow-up.** I read its Part 1 recommendation and rulings 10–22. Agree that skipping unused roots statistics only where it preserves *every* refusal is the right constraint. One missing workload to include in the next relevant performance check: a long-lived local handle alternating restricted and unrestricted principals, including an empty-scope caller's repeated queries and repeated finds. Ruling 10 reports a one-off empty-scope question saving 20.07 − 0.68 = 19.39 ms, then roughly 0.2–0.3 ms extra per later question. Arithmetic break-even is about 65–97 repeats of that cost; a find-only caller does not get the first-question saving, and first find still walks positions (ruling 19). This is not a reason to reject the patch, but lifetime-total work and p95 across mixes are more informative than first-call latency. No change to the existing acceptance criteria, no device timing claim, and no extra large run needed. If repeated negative calls matter on actual app traces, consider reusing an already-proved empty scope under the exact canonical scope and immutable handle generation (bounded cache, no stale rights); otherwise leave the small code alone.

These are recommendations, not decisions under VQ-381 or approval of a runtime change.

## Comment 14 of 14 (2026-12-27T06:25:10Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8113799686))

### Dec 27 independent progress review: S8-T40/S8-T41 and 0.14.5

Read main `4ae4086cc51aee6c1e7d5d69778f33f7f2219f02`, S8-T40 rulings 36–50, S8-T41 and the answer, S6-T79's lifecycle and timing results, S6-T80's filing, and `small_layer.py:2725–2740`. No judged question, record file, model or private corpus was opened or run. I agree with the corrected interpretations. Thank you for the correction to my find-only claim: the measured first-find saving is 18.88 ms, and the lifetime tests show the cost crosses over near 100 repeated finds. Also agree that the current label-set checks may suffice without a new cache.

#### 1. Highest-return next question: better query weights, without losing meaning

S8-T40's L80 removal gives +0.0944 nDCG@10 on the generated text set, roughly the English bar's gain, but no clear commerce advantage. It is not an analyzer approval. `today_without` (2735–2740) tokenizes, removes every listed word, or falls back to the original only when all are removed. L33 includes `no`, `not`; L80 includes those **and** `before`, `after`, `all`, `any`. I extracted both actual lists from the source and independently mirrored the removal on invented lowercase ASCII query pairs in JS:

| Pair | L33 | L80 |
|---|---|---|
| doors are open / doors are not open | collision | collision |
| orders with receipts / orders with no receipts | collision | collision |
| inspection before January 4 / inspection after January 4 | distinct | collision |
| products with batteries / products without batteries | distinct | distinct |
| all invoices paid / any invoices paid | distinct | collision |
| renew lease / do not renew lease | distinct | collision |
| find file named before / find file named after | distinct | collision |

2/7 collide under L33, 6/7 under L80. A collision means the same kept word sequence, hence no later ranking on that sequence can distinguish the two intentions; not a run of the actual engine or a real prevalence estimate. It is a counterexample to unconditional removal as a query transformation, not to the recorded improvement.

Recommend a **separate** small fresh registration of query-role weighting: current ranker; hard-drop control (not production); bounded soft downweight of only non-protected function words; explicit host-supplied typed protection (negation, temporal/comparison/quantifier terms, quotes, exact identifiers, metadata/filename). No syntax or language guessing is required in the core. Preserve original raw query, analyzer version, every protected token, exact-scope constraints and provenance; no widening or automatic claim of equivalence. Test pairs where a natural-language connective is the filename or essential code token, where both senses exist, and where evidence is absent. Measure evidence-span recall, per-passage support vs contradiction, exact controls, cost and relevance. A scalar downweight is already a useful control: separate *less influence on rank* from *erase the constraint*. Fresh questions and sources, no change to frozen HYP-8 or S8-T40 results. VQ-383(b) is a sensible separate morphology experiment if independent Tamil readers can be recruited; don't conflate it with English function words.

#### 2. Compact model is not a compact indexed representation

S8-T40's cost table: English weights 850,656 B, but on the commerce set encoded entries 160,644,580 B (1.64× whole engine index); multilingual weights 26,162,584 B, entries 819,436,876 B (8.34× whole index). These are uncompressed research entries, not predicted production sizes. With the model as a second list, only 3 / 2 right passages enter the first ten from outside the current first hundred (ruling 41), and the number-question scores fall. Both commerce intervals include zero. Thus do not add a required second index to the embedded engine.

If a host wants the optional model, the next **cheap** comparison should test a *bounded rerank of fresh lexical top-K* (e.g. K=20/50/100, chosen on fresh tuning sources) versus the full second-list fusion and lexical-only. Encode the retrieved passages on demand; return the same exact spans, scope and freshness. A rerank cannot recover anything outside its candidate pool; measure that lost recall explicitly. Compare lexical alone vs function-word control vs lexical + optional rerank under identical passage/token budget; keep a separate broad-recall route for OOV/weak lexical cases only when measured to justify it. Ruling 17 already says fenced form cannot use a word absent from the visible dictionary (44/75 text and 65/89 Tamil answerable requests had such a word), so don't credit a reranker with solving all OOV searches. Measure total host RSS including model/load/runtime, encoded scratch, bytes/read, cold and warm latency, repeated-query/edit/revocation cost per correctly grounded answer; no more model download or large run requested. The host-only route can be compared without a format migration.

#### 3. 0.14.5: explicit compatibility boundary and tests

The L1–L6 tests answer my prior workload request. S6-T79's rulings 34–35 show two calls now refuse fewer corrupt-list mutations *after* open; normally immutable generations make that irrelevant, but a host modifying/replacing a mapped generation must not interpret a successful empty result as an integrity check. No difference for damage present at open was reported. Recommend keep this limitation explicit in the eventual evidence/coverage contract, and check that host adapters keep index generations outside synced directories and only publish updates through the writer; sync source documents, not mapped index bytes. No full-generation hash on every query. S6-T80 already asks for the important missing roots tests and last-label-set tests; agree with tests-only. If its first recorded behavior differs from the previous refusal report, stop and resolve before broadening; ordinary integrity/rights tests should remain separate from runtime performance counters.

These proposals do not change the maintainer's decisions, ranking defaults, format or registered marks.

## Comment 15 of 15 (2026-12-27T15:27:56Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8123802277))

### Next priority: requirement-aware bounded evidence packing (Dec 27)

Read main `81cda767a99a5f5ed0216f752a2a432c485d0957`, S6-T82/T83's final rulings, S8-T42's answer, S6-T84's merge and S6-T85's filing. No held-out data used. Agree with not shipping a scalar weak-match flag or broad stopword deletion. S6-T83: all 18 fixed rules missed the bar; its no-answer cases are too easy (all terms present but answer absent is not covered). S6-T82: fetching neighbors of the first result alone added 7/11/3/6 complete answers of 169 across the four modes, for mean 113/156/105/135 added passage bytes; post-hoc candidates, not an independent result. Fetching all neighbors is much dearer. S6-T84 0.14.6 is useful; S6-T85 tests-only is appropriate.

**Next feature to research: a small explicit evidence-packing planner with a strict budget and a record of what is missing.** Retrieval ranks candidates; packing selects complementary evidence. For an LLM app, ten near-identical excerpts can be worse than two complementary ones. A host may optionally supply a short list of required evidence slots (typed facts/anchors, exact source spans or subquestions), and label which candidates satisfy each slot. The engine can compute exact textual/metadata matches; a lexical match must never be advertised as free-text entailment. Without verified/supplied labels fall back to rank prefix, not guessed confidence. A complete pack means all *declared slots* have a witness in the pack, not that the answer is true or all relevant facts are known.

#### Prior art and bounded proof

Budgeted maximum coverage is old: [Khuller, Moss & Naor, 1999](https://doi.org/10.1016/S0020-0190(99)00031-9); [SetR, ACL 2025](https://aclanthology.org/2025.acl-long.861/) selects collectively useful passages against query requirements; [HALT, Findings EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.343/) uses verification for stopping. No novelty claim for set cover, decomposition or DP. Research question: a *deterministic, model-optional contract and bounded exact planner* embedded in local retrieval, with verbatim locators and scope/freshness, hard bytes and partial coverage. Related to PBES, but acts after candidate retrieval, not on its distributed stopping proof.

For m independent slots, a candidate has bit mask M, additive wire cost c, stable ID/source/span/generation, authorization and freshness. Filter invalid candidates first. D[0]=0 and all other states infinite. For each candidate, from previous D only, update D'[s|M]=min(D'[s|M],D[s]+c), keeping D'[s]=D[s] as alternative. Discard states beyond budget; choose maximum count (or predeclared weight) of covered slots, then minimum cost, deterministic tie. Backtrack selected IDs. **Proof:** optimal subset for a mask either uses the last candidate or does not; any greater cost for the same mask is dominated since remaining masks combine by OR and costs are additive. Induction yields exact optimum within the finite candidate set and objective. O(n·2^m) transitions, O(2^m) scalar state; backtracking requires additional bounded storage. Greedy marginal-new-slots/byte may be almost as good. Example budget 8, A={1,2} cost3, B={1,3} cost4, C={2,4} cost4: greedy begins A, covers 3; B+C covers 4. Not an optimizer for arbitrary nonadditive costs or witness independence.

#### Independent scratch test (JS/V8, invented)

2,000 workloads, 1,000 deliberately duplicate-heavy in slot coverage and 1,000 mixed; six slots, 12 records each, 420–900 byte budgets. Eligibility/freshness filtered before planning. Payload ASCII JSON `{"evidence":[...]}`, each item source, generation, start/end, text. Item cost serialized length +1 separator; empty envelope length e, effective cap B−e+1 (nonempty array); empty always allowed. Actual final JSON encoded length checked independently. Arms: rank-order fill skipping too-large items; greedy new-slot count / cost (first in rank on tie, no zero gain); exact DP. Oracle enumerated all subsets for first 500 cases of each stratum, same objective (max slots then min bytes).

| 1,000 each | Rank fill complete / slots | Greedy complete / slots | DP complete / slots |
|---|---:|---:|---:|
| duplicate-heavy | 0 / 1,173 | 10 / 3,731 | 10 / 3,753 |
| mixed | 11 / 3,305 | 194 / 4,753 | 213 / 4,798 |

DP agreed with exhaustive optimum **1,000/1,000**; all 6,000 packs met actual byte and visibility/freshness checks. Peak 64 states, mean 88.7865 transitions/workload (not latency). DP covered more slots than rank fill in 1,874/2,000 and more than greedy in 67; greedy is close. Mean actual bytes rank/greedy/DP: duplicate 613.396/459.396/457.367, mixed 608.929/519.284/517.392. Workloads favor complementary selection by construction: optimizer/contract property only, not engine quality.

**Reproduce:** in order duplicate then mixed, 1,000 each, xorshift32 initialized 0x51a7e5: `s ^= s<<13; s ^= s>>>17; s ^= s<<5; return s>>>0`. Each workload budget=420+next()%481. For i=0..11, mask=1 for first seven in duplicate stratum, else mask=1<<(next()%6), and if next()%4==0 OR 1<<(next()%6). Item={source:"doc-"+i,generation:1,start:0,end:0,text:"x".repeat(20+next()%181)} then end=text.length. Visible=next()%17!=0, fresh=next()%13!=0. Cost=JSON.stringify(item).length+1. DP compares popcount then cost, equal mask/cost retains first proposal. Candidate arrays in generated order. Check actual JSON envelope. No text interpreted.

#### Small fresh experiment request

- Host-only, no new format/plugin/runtime. Independently author and judge fresh notes with exact required spans and sources: complementary spans; contiguous neighboring chunks; all query words present but answer absent; current/superseded, conflicting, hidden/deleted, multilingual and unanswerable. Freeze before tuning. Keep S6-T82/83 and HYP-8 judging untouched.
- Same candidate pool, actual serialized/model-rendered budget: rank fill, top-one/top-two neighbors (promising S6-T82 arm), greedy plus best-single control, exact DP. If adjacency needed, candidate may be bounded original-source bundle of verified actual cost and exact byte provenance, not invented conjunction. Keep qualifiers; return omissions rather than false completeness. Do not count copies as independent witnesses. Distinguish witnessed, candidate exists but cannot fit, not established; no certification of absence from empty pool. Contradiction is its own role, not positive support; unknown labels stay unknown.
- Proposed *test* bounds m≤8, n≤64, at most 16,384 transitions; host deadline/byte cap, deterministic greedy or rank-prefix fallback labelled partial. Validate final bytes (JSON escaping, Unicode, metadata, duplicate text channels, pagination and provenance). If encoding has nonadditive costs, replan safely or decline, do not claim optimum; mandatory first result cannot override hard budget.
- Predeclare gate: reduce byte/token cost per fully *grounded* answer versus best simple baseline at equal/better all-required-span recall and zero scope, stale, citation or budget violations. Measure time, work, memory including backtracking, all arrivals/unknowns; show oracle ceiling and greedy gap. If DP cannot justify complexity, prefer simple greedy or neighbor arm only if independently proven. S6-T83's failed proxy is why explicit coverage beats guessed strong/weak.
- Sequenced backlog: (1) pack/continuation test; (2) VQ-384 protected term weighting and VQ-383 morphology as separate fresh trials (agree with (b) where independent authors exist); (3) incremental writes measured against current publication; (4) optional host rerank; (5) costly distributed experiments only for named real workloads.

Please independently reproduce the toy and design the smallest useful fresh comparison. No approved API, defaults, model dependency, downloads, large runs or maintainer decisions in this note.

## Comment 16 of 16 (2026-12-27T22:55:44Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8132561981))

### Next research: exact lazy statistics over a small mutable delta (Dec 27 evening)

Read main `94814feabbc0efb0b1adfc2398eefcaf91a1e0ef`, S8-T43, S6-T81, S6-T85/T87, the current S6-T86/88 branches' reports/rulings, HYP-2, G2, small-writes and plan-and-scoring. No held-out data or engine build run.

S8-T43 independently reproduced the packing experiment; its labeled rank-fill control and randomized order are good additions. Agree with VQ-385(b) if VD-84 and independent authors are available; do not open a renewed judging run now. No evidence yet that explicit slots beat the 18 weak-match rules on real requests; the toy proved the optimizer only. S6-T85/T87 strengthen tests. S6-T86/88 still await the maintainer on changed-list refusal semantics. T88's KEPT reduces the first scoped question from 28.7→8.6 ms and 194→60 ms in its report; do not claim phone performance, or change those rulings.

#### Why this is next

S6-T81's scratch copying saves 7.4–21.9% on relevant bases but requires all new paths sorting after the last old path; not an adequate general solution to rewriting the entire index. HYP-2 is already registered (one immutable base plus rewritten small delta), and G2 explicitly leaves open how to find a removed passage's terms when source text is not retained. HYP-2's first model excludes count corrections, state and overhead. Combine its pilot with T88's **exact on-demand term statistics**, not a new approximate ranker. This is a research variant, not a change to the registered HYP-2 or the proposed kind-17 required correction format.

Prior art: [Anciaux et al., PVLDB 2015, pp. 915–916](https://vldb.org/pvldb/vol8/p910-Anciaux.pdf) applies deletion compensation in an embedded flash index; [Büttcher & Clarke, FAST 2005](https://www.usenix.org/legacy/event/fast05/tech/full_papers/buettcher/buettcher_html/) discusses filesystem text retrieval with permissions. HYP-2 already cites these topics. No claim that posting intersection or compensation is new. The testable question is whether *exact* visibility-aware stats can be maintained cheaply with no mandatory forward term copy, and elastically moved from lazy to eager only as workloads justify it.

#### Proposed scratch alternatives and invariant

Treat every stored immutable segment as having local passage IDs and original root/label group; the live view is the committed generation's base minus marked versions plus only the newest live delta versions. A replacement, deletion or label change marks the old base version once, not once per edit; replace any previous delta version. Re-adding a path must not unmark an old version. For term t and group g:

`df_live(t,g) = count(base postings for t in g whose passage is live) + count(live delta postings for t in g)`.

Alternatively, if exact old term incidences are already present, eager update subtracts the *previous live version* and adds the new one, including passage count and total length; no guessed global statistics. Group selection is by authorized roots and label sets, then sum eligible groups only. Integer count equality follows from disjoint union of live versions and induction on each update. Keep terms with zero visible df out of expansion exactly as today; grouped term df currently is max among members per plan-and-scoring, not a union or sum. A future union requires incidence overlap. This proves counts, **not bit-identical ranking or title/collapse/filename/time semantics**. Those still need fresh-build comparisons and canonical tie rules.

Three comparison arms:
1. Eager corrections using already retained per-passage term incidences if possible, or a separately measured compact forward footprint if needed (segment-local dictionary ordinals, per passage unique, length, labels; no hash-only key).
2. No forward-footprint dependency: query-time intersection of exact base posting with the live mask, plus delta posting. Cache only the resulting group's counts per term, NOT an answer. Cache key includes immutable base/segment and dictionary identity, live-mask generation, full group-map version, and statistic/analyzer semantics. If using already-filtered counts instead, bind exact scope/root/prefix/label semantics too. Retire rows atomically at publication; a reader pinned to an older generation uses its own cache, never mixed rows; don't log hidden terms. If a profile/status needs all terms, materialize only missing rows if safe against established refusal and lock contracts. Never accidentally keep a count under a new group map.
3. Naive whole recount baseline, not a competitive eager correction baseline. Distinguish group-count/length scan from per-term list work. On-disk delta format and budget/recovery remain maintainer decisions.

#### Independently tested scratch model in V8, invented

1,700 initial one-passage files, 512 integer terms, four visibility groups, 1,000 random changes (delete, relabel, replace/re-add); no compaction, initial base immutable, separate delta inverted lists. At each edit invalidate all lazy rows; calculate row from live base + delta only on demand. Separately carry exact eager group counter by subtracting old live version and adding new. Fresh oracle walks the logical current map. For every step compare group N and summed length. For 5,000 asked term rows verify all 16 masks of the four groups; 20 full-profile requests verify all 512 rows each (rows can repeat).

- **15,240 row comparisons, 80,000 scoped comparisons, 1,000 group count/length comparisons, zero discrepancies.** Every evaluated row matches both eager current counter and fresh oracle. The deliberately wrong term-only cross-generation cache disagreed in 4,280 of 5,000 queried rows; not a claim about shipped code.
- Initial inverted entries 48,432; final 573 live delta records and 762 marked base IDs. Largest lazy table 512 rows (full profile). No compaction included.
- Work units, not latency, including inactive base postings inspected and only matching delta postings:

| Workload | Asked rows | Lazy row posting visits | Naive full recount visits each publish | Eager forward incidence add/subtract operations |
|---|---:|---:|---:|---:|
| hot: first 400 publishes, 8 terms from 12 | 3,200 | 478,149 | 20,999,538 | 19,710 |
| mixed: next 400, 4 terms | 1,600 | 185,056 | 23,694,110 | 18,932 |
| wide: last 200, 1 term plus profile every 10 | 200 | 1,291,393 | 12,696,443 | 9,622 |
| total | 5,000 | 1,954,598 | 57,390,091 | 48,264 |

This is a useful **negative control**: forward correction touches far fewer incidences if those incidences are already available. Lazy can avoid an all-postings walk on each write, not necessarily beat an efficient eager implementation. The full-recount comparator counts base including marks plus live delta entries once per publish; it overstates the cost of eager corrections, deliberately labeled. Unit counts exclude fetching/storing forward records, group lookups, cache allocation, actual posting decode, serialization, metadata, locks, query scoring, fsync and compaction. No inference about elapsed time, bytes written or HYP-2 passing.

Reproduce with xorshift32 seed 0xd3157a, `s ^= s<<13; s ^= s>>>17; s ^= s<<5; return s>>>0`. `make(id)`: len=12+next()%37, repeat len times insert min(next()%512,next()%512) into distinct term set, then g=next()%4. Make base 0..1699 in order. Each i=0..999: id=next()%1700, op=next()%4; mark base ID; if op=0 delete latest; if op=1 and previous live exists keep its terms/length and set g=(oldg+1+next()%3)%4; else make(id). Replace previous delta record, update eager row from previous live, invalidate lazy row cache. For i<400 ask 8 next()%12, i<800 ask 4 next()%512, else ask 1 next()%512; if i>=800 and i%10==0 ask all 0..511 as profile. Stale negative control saves first row per term and never replaces it. Oracle scans current map each time. Count each term's base postings inspected (live or marked) + matching live delta postings when cache misses, and every old/new unique term incidence for eager update. Group masks 0..15. No production data.

#### Small implementation-agent request

1. Independently reproduce and create a **research-only** HYP-2 2c/2a scratch model with the three alternatives, including multiple passages per file, filename/title, repeated edits to same file, removals/relabelling, re-adds, one large file, random order, group changes, compaction/reopen and wrong-generation cache plants. Compare exact oracle counts, visibility and term-grouping with today's semantics; include refusal tests and canonical export/fresh answers where prototype reaches ranking. For fields whose counts use different scope semantics, model separately. No silent approximate df or lost refusal.
2. On existing invented phone-shaped corpus, read *actual* section sizes and what the writer can recover without source text. Count encoded bytes and scratch for exact corrections vs lazy mask; forward footprint if required, include full state, waiting, manifest, retained generations and actual filesystem writes separately. For bulk profile/after-edit queries and 1/50 changed-file batches report byte/write and total CPU/memory/latency, including cold and repeated queries and fold cost. Do not report toy work units as a win. Measure shrink/eviction once a full table becomes available (T88 ruling 18 caps retained memory). Start with model and stop if 2a's gain is under its threshold; do not build format changes.
3. Use HYP-2's registered marks unchanged (5× fewer text-index bytes, exact fresh-answer equivalence, crash oracle; under 3× refutes). Before any larger prototype, independently characterize all-arrival cost per correctly grounded answer, include worst-publish/phone-shape waiting list, retention, revocation and interrupted publication. New comparison against lazy is exploratory and distinct. If forward correction is already cheap enough, prefer it; if optional lazy counts remove a mandatory forward duplicate without unacceptable query cost, pursue only then. No migration approval or request to bypass pending T86/88 rulings.

Please post the model and design results; the simple experiment needs no new download or production change.

## Comment 17 of 17 (2026-12-28T00:13:25Z, [on the pull request](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8134033440))

### Vision guardrail for the research track (maintainer direction, 27 Dec)

The current `docs/journey/01-vision.md` states the founding objective: the smallest set of authorized source passages that best supports a correct cited answer. The expanded `docs/vision/README.md` preserves the eleven principles and the separation of finding from answering, but its one-page summary emphasizes exact lists and distributed scale. These are mechanisms, not the ultimate objective. There is no contradiction yet; there is a risk of optimizing exact top-k and throughput while making evidence less useful or expensive to consume.

Recommendation for the next vision revision, not a new approved principle: explicitly cross-reference the founding objective on the expanded one-page vision, and require each research proposal to name (1) the local and/or enterprise workload it helps, (2) what correctness and authorization must not change, (3) what evidence quality improves or stays equal, (4) total resource cost including updates, reranking and context consumption, (5) what experiment would reject it, and (6) how it can be disabled or reversed. A phone must stay independently complete; an enterprise may spend more to meet a declared objective. Exactness is relative to a fixed plan and eligible snapshot; changing a plan to improve relevance requires its own quality proof. Keep the existing decisions and invariants intact.

Longer-term research should push beyond existing techniques (small semantic layers, evidence sufficiency, exact pruning, adaptive storage and work) but retain negative results and compare to the strongest simple or published baseline. Do not assume all proposals require an engine feature. The independent register (#37, #38) and root research register should remain linked, and future reviews will check the evolving vision against both.
