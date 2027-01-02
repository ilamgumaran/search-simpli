# Reusing retrieval work after an unrelated edit

2 January 2027. Independent proposed research; main read `7dfe69d4a86ac9a1379fbecd3f26d966fee36f9c`. No engine, format, contract, package or maintainer decision change.

## Why this matters

The founding and expanded vision are unchanged in the twelve-commit comparison since PR 48's merge. The two priorities remain safe incremental updates and a small local engine that can supply reliable context. [The semantic evidence cache proposal](../../../proposals/semantic-evidence-cache.md) binds hits to the current snapshot and invalidates on edits. Correct starting point. But when incremental indexing publishes frequently, an exact repeat can miss on every unrelated edit.

Can we avoid re-reading postings when relevant evidence has not changed, without trusting old scores or prior permissions? This is a secondary research question, **not** a reason to delay the confirmed authorization and recovery repairs in [S8-T87](../../../tasks/S8-T87.md), step 1 of [incremental updates](../../design/incremental-updates.md), or the bounded-memory builder. The new S8-T87 runs confirm the old and proposed effective rights must both be considered during a failed content update; I agree with its suggested withdrawal at an unrepresentable union and a separate write authority, with effective root + file labels, including nonempty-but-weaker policies. The maintainer has not decided either. No cross-snapshot caching until a trusted current publication is established at each request and those hazards are resolved.

## Prior art (primary sources)

- [Blanco et al., Caching search engine results over incremental indices, SIGIR 2010](https://www.dc.fi.udc.es/~roi/publications/sigir2010b.pdf): uses selective invalidation predictors; reports tradeoff between redundant invalidation and stale traffic. It is not an exact evidence-freshness proof. Read abstract and search excerpts of the conclusion and predictor.
- [Lucene 10.3.2 index API](https://lucene.apache.org/core/10_3_2/core/org/apache/lucene/index/package-summary.html): immutable segment cores plus per-commit live document and value changes; segment document numbers are not global durable identities. Reusing unmodified parts is established practice. Read the official description.
- [Prior Simpli exact statistics probe](2026-12-27-delta-statistics.md) found a term-only count cache disagrees on 4,280 of 5,000 asked rows after mutations. Our new question is reuse of complete candidate discovery while recomputing current scores, or reuse of the whole exact result only under a stronger dependency test. No claim of algorithmic novelty.

## Three arms and the contract

A. Same-snapshot exact result cache, the simplest correct baseline. B. Exact result with a *dependency certificate*. C. A bounded complete candidate roster, re-ranked at the new snapshot; no old score or old evidence is returned. D. Term-only result replay is a planted negative control. Compare against uncached indexed query. None is a semantic equivalence proof.

For a restricted first study: exact content-only single or multi-term disjunction, no synonyms/fold/fuzzy, proximity, vectors, filename, collapse, partial search, or additional features. All matched candidates are enumerated. Use stable current passage identity, not a generation's path ordinal; a compaction that cannot relate identities invalidates. Cache the exact effective request; no sharing across trusted principals, filters, scope, or policy epochs. Keep no passage text.

With a fixed plan, make a term revision change whenever a file that contains that term is touched (old OR new term set, including deletion, changed contents, moved locator and relabel; use stricter invalidation if uncertain). Revisions must not wrap, survive reuse of an old generation identity, or miss an operation: bind to current verified manifest/part lineage and verified complete sequence of changes. The toy uses process-local counters only. In the actual engine any missing or untrusted change history, scope/policy/coverage change, lexicon/analyzer/version change, unsupported filter, corrupted stream, rebuild or changed identity refuses the shortcut. Never bypass stream/corruption verification merely because a stored result exists. Compute any record, citation, coverage status and response generation from the current snapshot.

Under those assumptions identical query term revisions and scope imply the exact visible candidate roster is unchanged. For B additionally require *all* ranking dependencies identical: exact scoped N, sum of lengths, term df, corpus and scoring semantics; candidate versions and ordering invariant. Then it is the same scorer on identical inputs. For C fetch current scoring inputs and recompute on every candidate (including ties), not just the previous top K. C may use present roster membership to derive term df only if exact membership is known; otherwise count current stats. Roster size must fit a bounded admission policy; any missing entry or skipped postings means a normal search, never partial context advertised as complete. For actual Simpli group rarity, expansion, prefix visibility, plan identity, mixed fields, source versions, cursor, ranking/citation/coverage behavior are broader than this toy; default mode is **not** covered.

Why D is wrong even if no candidate is changed: a nonmatching visible file changes length; the average changes; BM25 scores can change. Deleting a nonmatching file can change N. Even when the returned IDs happen to be equal, exact scores and ties may not be. Reusing only the old top K to rerank is not certified when score inputs change.

## Bounded invented experiment

Ran the following in a hosted JS interpreter. Each profile has 1,600 single-passage records, three drawn terms drawn from 128 (duplicates deduped; binary tf), 24 request IDs (12 distinct two-term requests), eight requests per update (hot repeat pattern), 360 updates, K=10, one fixed abstract reader with no private label. No actual documents or engine. The fixed-length and background profiles direct three in four changes to documents containing none of the query terms, with lengths constant in the first and variable in the second. Mixed changes random records. Every 23rd update toggles a label and conservatively invalidates all candidates via a policy epoch. The roster cap is 256 IDs per entry. All three profiles include changes to both matching and nonmatching records. Every request computes a fresh exact mathematical oracle, including content-version identity and score. The scorer is a binary-tf BM25-like toy, not Simpli's bit-level formula. The synthetic RNG and workload are arbitrary, not a model of measured user traffic.

```js
function run(profile){
let seed=8193,rand=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0};
const N=1600,V=128,Q=24,steps=360,K=10,cap=256;
let docs=[],rev=new Uint32Array(V),epoch=0,gen=0,mutations=0;
function make(old,onlyNoise){
 let a=onlyNoise?old.a.slice():[rand()%V,rand()%V,rand()%V];
 return {a:[...new Set(a)].sort((a,b)=>a-b),len:profile==="fixed"?24:16+rand()%17,label:old?.label??(rand()%5===0?1:0),v:old?old.v+1:0};
}
for(let i=0;i<N;i++)docs.push(make(null,false));
let asks=Array.from({length:Q},(_,i)=>[i%12,12+i%12]), exact=new Map(),allGen=new Map(),rosters=new Map(),unsafe=new Map();
let z={queries:0,genHits:0,certHits:0,rosterHits:0,unsafeHits:0,unsafeWrong:0,certWrong:0,rosterWrong:0,fullVisits:0,genVisits:0,certVisits:0,rosterVisits:0,rosterScores:0,fullScores:0,stampWrites:0,capMiss:0,certChecks:0,rosterChecks:0,peakIds:0};
function calc(q){
 let n=0,L=0,df=[0,0],ids=[],visits=0;
 for(let i=0;i<N;i++){let d=docs[i];if(d.label)continue;n++;L+=d.len;let hit=false;
 for(let j=0;j<2;j++)if(d.a.includes(q[j])){df[j]++;visits++;hit=true}
 if(hit)ids.push(i)}
 return {n,L,df,ids,visits};
}
function score(q,ids,s){
 let result=ids.map(i=>{let d=docs[i];let v=0;for(let j=0;j<2;j++)if(d.a.includes(q[j]))v+=Math.log(1+(s.n-s.df[j]+0.5)/(s.df[j]+0.5))*2.2/(1+1.2*(0.25+0.75*d.len/(s.L/s.n)));return [i,d.v,v]});
 result.sort((a,b)=>b[2]-a[2]||a[0]-b[0]);return JSON.stringify(result.slice(0,K));
}
for(let k=0;k<steps;k++){
 let id=rand()%N,old=docs[id],next=make(old,false);
 if(profile==="background"||profile==="fixed"){
   // Concentrate most changes on documents outside query vocabulary.
   if(k%4!==0){let candidates=docs.map((d,i)=>d.a.every(t=>t>=24)?i:-1).filter(i=>i>=0);id=candidates[rand()%candidates.length];old=docs[id];next=make(old,true);}
 }
 if(k%23===0){next.label=old.label^1;epoch++}
 for(let t of new Set([...old.a,...next.a])){rev[t]++;z.stampWrites++}docs[id]=next;gen++;mutations++;
 for(let j=0;j<8;j++){
 let qi=j===7?rand()%Q:rand()%8,q=asks[qi],key=qi,s=calc(q),truth=score(q,s.ids,s),stamp=q.map(t=>rev[t]).join(",")+":"+epoch,
 cert=stamp+":"+s.n+":"+s.L+":"+s.df.join(",");
 z.queries++;z.fullVisits+=s.visits;z.fullScores+=s.ids.length;
 const g=allGen.get(key);if(g===gen)z.genHits++;else{z.genVisits+=s.visits;allGen.set(key,gen)}
 let a=exact.get(key);z.certChecks++;if(a?.cert===cert){z.certHits++;if(a.truth!==truth)z.certWrong++;}else{z.certVisits+=s.visits;exact.set(key,{cert,truth})}
 let u=unsafe.get(key);if(u?.stamp===stamp){z.unsafeHits++;if(u.truth!==truth)z.unsafeWrong++;}else unsafe.set(key,{stamp,truth});
 let b=rosters.get(key);z.rosterChecks++;
 if(b?.stamp===stamp){z.rosterHits++;if(score(q,b.ids,s)!==truth)z.rosterWrong++;z.rosterScores+=b.ids.length;}
 else {z.rosterVisits+=s.visits;z.rosterScores+=s.ids.length;
 if(s.ids.length<=cap)rosters.set(key,{stamp,ids:s.ids.slice()});else{z.capMiss++;rosters.delete(key)}}
 z.peakIds=Math.max(z.peakIds,[...rosters.values()].reduce((a,b)=>a+b.ids.length,0));
 }
}
return {profile,N,V,Q,steps,K,cap,mutations,...z}
}
for(let p of ["fixed","background","mixed"])console.log(run(p));
```

| Profile | Requests | Same-generation hits | Certified exact hits | Roster hits | Unsafe term-only hits / wrong |
|---|---:|---:|---:|---:|---:|
| Fixed length | 2,880 | 854 | 2,519 | 2,519 | 2,519 / 0 |
| Background, variable lengths | 2,880 | 869 | 1,117 | 2,513 | 2,513 / 2,350 |
| Mixed | 2,880 | 867 | 1,157 | 2,334 | 2,334 / 2,035 |

All 8,640 requests: **0 incorrect certified or roster outputs** versus the fresh oracle; 4,385 wrong exact results among 7,366 unsafe term-only hits. Wrong includes changed scores, not necessarily changed answer. For variable-length backgrounds the strong certificate loses many hits and the roster remains useful for candidate discovery.

| Profile | Fresh posting entries | Generation-cache miss entries | Certificate miss entries | Roster miss entries | Roster candidate scores (same as full) |
|---|---:|---:|---:|---:|---:|
| Fixed length | 170,285 | 119,979 | 21,394 | 21,394 | 168,836 |
| Background | 161,652 | 112,945 | 98,955 | 20,606 | 160,260 |
| Mixed | 156,824 | 109,516 | 93,727 | 29,546 | 155,381 |

These are **counts of abstract matching posting entries on misses**, not measured bytes, timing or even measured traversal costs. All rows actually run a fresh full map scan as the oracle, including N/L/df, on every request; **none of its work is claimed saved**. In a real implementation the certificate must obtain current stats cheaply, and the roster arm must account for current stats work, document/term membership lookup, eligibility, score computation, hydration and validation. Roster scoring saves none of the candidate score evaluations. At most 1,417 cached IDs across 24 entries in this run (5,668 bytes at four bytes per ID, not actual JS heap); no cap misses. Term stamp writes were 1,337 / 1,334 / 2,118, with 2,880 stamp checks per arm per profile. No model embeddings, additions/deletions/compactions, crash, I/O, concurrency, held-out questions or latency run. Active records never change path here; this assumes stable identities that the proposed segmented index must establish.

## Next gate and decision

Request a small independently reproduced host-only pilot after exact segmented queries and rights/recovery are settled. First instrument real 100 MB / 1 GB invented fixtures to measure (1) actual repeated exact-query rate under incremental edits, (2) proportion of updates with zero intersection of old OR new query terms, (3) scoped N/L/df change distribution, (4) complete roster size, including long/hot terms and narrow scope and (5) cost of obtaining old term incidences; no new mandatory forward dictionary solely for this proposal. Compare the already-strong same-generation cache and a normal fresh search, using identical immutable manifests, exact effective request, host resource budgets and fixed tests; not a semantic shadow win. Bound cache at the host, no disk persistence or privacy-sensitive trace, LRU/cap fallback.

Plant additions, deletes, re-add, cross-root move/relabel, root policy change, changed average length without term overlap, top-K winner outside old K, same count/different postings, leading path insert, cutoff ties, stale/corrupt/reused segment identity, missing change log, wrap, open failure and permission changes between validation and output. Include actual byte/citation/read-back/coverage equality and rank/score bits where contract requires it; no stale output or silent partial results. Re-run full engine on every arm's outputs in the diagnostic; don't charge the independent oracle to the hypothetical fast path. Separate measured hit/miss latency, memory, stamp updates and full scorer/verification I/O, with peak/steady and resource cost per correctly grounded answer. Declare scope-restricted correctness gate zero errors; even a correct optimization is not useful without work savings over same-generation replay. Stop if stamp/accounting costs, roster cap misses or required current stats/validation erase the gain. Do not give approximate semantic reuse an exact label.

**Order:** S8-T87 correctness repairs still proposed, not implemented; then true incremental update and bounded construction, then exact candidate reuse if measurements justify. This may become the exact foundation of an optional semantic cache (different query means fresh ranking/discovery; at most suggest candidates), never a cached answer or semantic authorization decision. No permanent data structure, new format or decision is approved.