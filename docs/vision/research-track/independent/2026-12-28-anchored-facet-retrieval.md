# Independent research: anchored multi-fact retrieval, and why matching every term is not enough

**Date:** 28 December 2026. **Status:** exploratory, Proposed; no engine change, no new registered hypothesis, no change to frozen marks. Main `7acea82a360266187abae8425931a9c9de69d352` (0.14.10). OpenAI ChatGPT reviewer; exact model build not exposed. Read the 1 GB stage's aggregate report and the research agenda/previous evidence-packing and polarity records. No held-out texts/questions/results opened; no engine or local-model run. User asked to challenge and redesign internal algorithms where measured bottlenecks require it.

## Why

The [1 GB ladder report](../../../../benchmarks/ladder/1gb/report.md) found both required places for only 19 of 67 distinct two-file needles in each completed build mode. A packer can only choose from what retrieval found. This is distinct from the earlier bounded complementary passage packing probe, which assumed already available labeled candidates. We need a lightweight way to find complementary evidence without always invoking another LLM, and without sacrificing the original query intent.

Prior work (official proceedings abstracts opened; papers not read whole yet):
- [When Should Queries Be Decomposed? A Stage-Aware Study of Query Decomposition for Multi-Condition Retrieval](https://aclanthology.org/2026.findings-emnlp.1644/), Findings EMNLP 2026: decomposition in initial retrieval can damage performance by diluting context; authors retain the joint query for retrieval and use decomposed constraints during reranking.
- [Question Decomposition for Retrieval-Augmented Generation](https://aclanthology.org/2025.acl-srw.32/), ACL Student Research Workshop 2025: LLM subqueries, pooled passage retrieval and reranking for multi-hop questions.
- [Adaptive Information Seeking for Open-Domain Question Answering](https://aclanthology.org/2021.emnlp-main.293/), EMNLP 2021: a learned policy chooses among retrieval actions and answering.

No novelty claim for subqueries, entity anchoring, diversification or choosing what to retrieve next. Existing PBES/purpose-bounded search and evidence packing address related questions. This probe isolates whether **plain lexical facet balancing** is enough without a model or additional index.

## Mechanism and controlled toy

Host supplies a hard entity anchor and one or two requested term facets. Keep anchor fixed for every arm; rank only matching documents, never use this as a substitute for engine rights. BM25-family contribution (k1=1.2, b=.75, avg and IDF from the invented world). No neural model. Joint top-10 vs round-robin by per-facet lexical scores within the same top-30 candidate pool vs round-robin over all anchor-matching candidates. Keep output <=10; no learned weights. Ranking uses only token counts and lengths. Relevance bits are **oracle labels, never scorer features**. All rows differ by stable ID, randomized tie key; accessible in this toy. No claim that word presence entails a fact.

2,000 independent invented worlds, 100 rows each, seed 0x8ac27d91. 500 worlds in each class: one fact; two facts in separate rows with distractors biased toward one facet; two facts with distractors that mention both; a required second fact absent everywhere. Correct rows have their facet 1–4 times; popular distractors often use it more, and do not support it by construction. This is an intentionally difficult term-level stress test, not an estimate of a natural corpus or the ladder. Hard anchor is already known. No actual prose, source scope, chronology, related identities, byte cost, end-to-end answer accuracy or semantic model. All ranks use the same simulated scoring, not the Zig engine.

| Class (500 each) | Joint top 10: all facts | Balanced top 30: all facts | Balanced all candidates: all facts | Oracle full coverage exists within top 30 |
| --- | ---: | ---: | ---: | ---: |
| One fact | 260 | 260 | 260 | 500 |
| Two facts, skewed mentions | 34 | 42 | 42 | 472 |
| Two facts, overlapping distractors | 0 | 7 | 7 | 352 |
| Missing second fact | 0 | 0 | 0 | 0 |

Across the 1,000 two-fact answerable worlds: modest +15 complete cases (1.5 percentage points), no lost complete case in this deliberately constructed draw; widening facet candidates to the full anchor set adds no complete case. There are 824 worlds whose top 30 already contain both true facts. This is an oracle upper bound, not a realizable method. Better relevance signals within a bounded pool may matter much more than another index or larger retrieval list. There is no evidence from this toy to implement this heuristic.

A dangerous stopping heuristic is "each requested facet was matched somewhere in the returned text". In the 500 worlds with the second fact entirely absent, both joint and balanced output show both terms in 497 worlds. Neither has true all-fact coverage. Even the two answerable overlap class produces lexical-complete flags in 500/500 but actual all-fact coverage in 0 or 7. A term count, score gap, or lexical coverage bitmap cannot certify entailment. If two authorized current passages have identical ranker features but only one supplies the fact, a deterministic ranker using only those features cannot tell them apart. If the host asks an affirmative proposition versus a whether-question, even denial may be relevant and must be represented separately.

The toy counts facet score inspections, not time: in split worlds top-30 round-robin sees 27,046 facet-row pairs vs 28,006 all candidates; overlap 28,196 vs 30,086. Scoring was already performed in this script; no extra CPU comparison claimed. The negative signal is clear: balancing lexical terms is not the missing semantic layer.

## Next candidate to test, not to ship

First protect exact entity, time/number, negation and scope on **one** full query; collect small top-K candidates (20/50/100, fixed before a fresh trial). A host may optionally pass compact typed evidence requirements such as entity, relation, value/unit, time and polarity. Where structured metadata or an explicit source field exists, perform inexpensive deterministic checks; where it does not, mark support/contradiction/unknown and let optional host reasoning or a bounded reranker judge the actual cited span. A trusted label of "term matched" is not "fact satisfied". Do not infer the label from token similarity alone. If coverage cannot be established, optionally issue one targeted missing-fact subquery with the same hard anchors, snapshot and rights, and merge evidence under the original budget (no widening on failure). Stop at verified coverage, explicit budget, or unknown; no guarantee of absence unless a complete eligible search proves it. No new model in Zig, no forced multi-query path; an ordinary single-fact query should pay no extra retrieval.

Compare on freshly independently written, non-frozen multi-source and hard-negative cases: (1) present full query and rank-fill; (2) labeled/lexical balancing with equal context budget; (3) optional bounded host reranker on joint candidate pool, with true candidate-recall ceiling and per-case harm reported; (4) always-split retrieval and rerank; (5) selective missing-fact follow-up only when a checker identifies uncertainty. Oracle spans compute the reader's ceiling, not a production candidate label. Include exact anchor missing/alias/duplicate, unrelated mentions, contradictions and missing fact, caller can/cannot see the evidence; separate positive support vs relevance. Record extra posting visits, decoded bytes, host CPU/memory, model tokens and time, query count, complete evidence and correct grounded-answer cost. Compare to HYP-10 first and register marks and sample size before new judging. Do not repurpose Set 1 or C0 after it is seen. Stop any proposed engine feature if no material gain over simple ranking or if it silently drops an exact intent/rights constraint. This is independent research to consider alongside the incremental storage priority, not a new runtime task.

## Reproduce

Standalone JavaScript, tested in hosted V8; no input files, network or dependencies used by the probe.

```js
let seed=0x8ac27d91;function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}const int=n=>Math.floor(rnd()*n);const K=10,P=30;let out={};for(let mode of ['single','split','overlap','missing']){let s={worlds:0,answerable:0,baseline:0,poolDiversify:0,allDiversify:0,poolCeiling:0,bWins:0,bLoses:0,aWins:0,aLoses:0,baselineFacts:0,poolFacts:0,allFacts:0,baselineNoLabel:0,poolNoLabel:0,allNoLabel:0,poolOps:0,allOps:0,baselineLexComplete:0,poolLexComplete:0,baselineFalseComplete:0,poolFalseComplete:0};for(let t=0;t<500;t++){let slots=mode==='single'?1:2,rows=[];function make(mask,anchor,a,b){rows.push({id:rows.length,mask,anchor,tf:[a,b],len:12+int(100)+a+b})}
if(mode==='single')make(1,1,1+int(4),0);else if(mode==='missing')make(1,1,1+int(4),0);else{make(1,1,1+int(4),0);make(2,1,0,1+int(4))}
while(rows.length<100){let anchor=rnd()<.30?1:0,a=0,b=0;if(anchor){if(mode==='split'||mode==='missing'){a=rnd()<.85?1+int(6):0;b=rnd()<.16?1+int(3):0}else if(mode==='overlap'){a=rnd()<.8?1+int(6):0;b=rnd()<.8?1+int(6):0}else{a=rnd()<.55?1+int(5):0}}else{a=rnd()<.5?1+int(4):0;b=slots===2&&rnd()<.5?1+int(4):0}make(0,anchor,a,b)}
// random tie keys remove preference for planted early rows
for(const x of rows)x.tie=rnd();let avg=rows.reduce((a,x)=>a+x.len,0)/rows.length;let idf=Array.from({length:slots},(_,j)=>{let d=rows.filter(x=>x.tf[j]>0).length;return Math.log(1+(rows.length-d+.5)/(d+.5))});for(let x of rows){x.score=idf.map((w,j)=>{let f=x.tf[j];return w*(f*2.2)/(f+1.2*(.25+.75*x.len/avg))});x.sum=x.score.reduce((a,b)=>a+b,0)}
let ranked=rows.filter(x=>x.anchor&&x.sum>0).sort((a,b)=>b.sum-a.sum||a.tie-b.tie);
let pool=ranked.slice(0,P);
function diversify(src){let lists=Array.from({length:slots},(_,j)=>src.filter(x=>x.tf[j]>0).sort((a,b)=>b.score[j]-a.score[j]||b.sum-a.sum||a.tie-b.tie));let seen=new Set(),picked=[];while(picked.length<K&&lists.some(l=>l.length)){for(let l of lists){while(l.length&&seen.has(l[0].id))l.shift();if(l.length&&picked.length<K){let x=l.shift();picked.push(x);seen.add(x.id)}}}for(let x of src)if(picked.length<K&&!seen.has(x.id)){picked.push(x);seen.add(x.id)}return picked}
let a=ranked.slice(0,K),b=diversify(pool),c=diversify(ranked);let cover=xs=>xs.reduce((m,x)=>m|x.mask,0),A=cover(a),B=cover(b),C=cover(c),T=slots===1?1:3;let pc=x=>((x&1)?1:0)+((x&2)?1:0);let lex=xs=>xs.reduce((m,x)=>m|(x.tf[0]>0?1:0)|(slots===2&&x.tf[1]>0?2:0),0),LA=lex(a),LB=lex(b);s.baselineLexComplete+=LA===T;s.poolLexComplete+=LB===T;s.baselineFalseComplete+=LA===T&&A!==T;s.poolFalseComplete+=LB===T&&B!==T;s.worlds++;s.poolOps+=slots*pool.length;s.allOps+=slots*ranked.length;
if(mode!=='missing'){s.answerable++;s.baseline+=A===T;s.poolDiversify+=B===T;s.allDiversify+=C===T;s.poolCeiling+=cover(pool)===T;s.bWins+=B===T&&A!==T;s.bLoses+=A===T&&B!==T;s.aWins+=C===T&&A!==T;s.aLoses+=A===T&&C!==T}
s.baselineFacts+=pc(A);s.poolFacts+=pc(B);s.allFacts+=pc(C);s.baselineNoLabel+=a.filter(x=>!x.mask).length;s.poolNoLabel+=b.filter(x=>!x.mask).length;s.allNoLabel+=c.filter(x=>!x.mask).length;}out[mode]=s}console.log(out);
```
