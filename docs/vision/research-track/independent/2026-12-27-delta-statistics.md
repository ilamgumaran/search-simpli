# Exact statistics for incremental updates

27 December 2026. Proposed research; no product change. Main read: `94814feabbc0efb0b1adfc2398eefcaf91a1e0ef`. Related [HYP-2](../hyp-2-a-small-delta.md), [G2](../../tasks/G2-removal-marks.md), [small writes](../../design/small-writes.md), [S6-T81](../../../tasks/S6-T81.md), and S6-T86 / S6-T88 work in progress. [Original research comment](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8132561981).

## Question and prior art

Can a small, immediately searchable delta keep exact scoped document frequencies, with no mandatory stored forward copy of terms? S6-T81's byte-identical old list copy helps when new paths sort last, not arbitrary edits. HYP-2 already proposes a simple immutable base and delta, and G2 asks how to recover removed terms when source text is not kept. HYP-2's model excludes count corrections/state/filesystem overhead. S6-T88 explores on-demand statistics on an immutable handle; the proposed research variant explores the intersection with versioned live masks, not its production implementation.

[Anciaux et al., PVLDB 2015](https://vldb.org/pvldb/vol8/p910-Anciaux.pdf) describes embedded index deletion compensation. [Büttcher and Clarke, FAST 2005](https://www.usenix.org/legacy/event/fast05/tech/full_papers/buettcher/buettcher_html/) discusses permission-aware filesystem text search. These ideas are not new. The trade to measure is exact scoped counts at low overall cost, including finding old incidences, write amplification, cache invalidation and reader isolation.

## Invariant and alternatives

A live view is immutable base postings minus marked versions plus the live newest delta postings. Replacement, deletion or label change masks the old base version once and replaces any previous delta version; a re-add never unmasks an earlier version.

For term t and visibility group g, df_live(t,g) = count of live base postings for t in g + count of live delta postings for t in g. Compute group passage count and length in the same view. Sum only groups allowed by the request. Integer count equality follows by disjoint union. Alternately maintain exact counters by subtracting the prior live version and adding the new version. This is not equivalence of floating-point scores, grouped words, title/filename behavior or ordering: those deserve separate fresh-build oracle comparisons. Today's plan uses the largest df among members for a group, not their sum; a future union requires knowing overlap.

Compare:
- Eager correction from prior term incidences, if retained, or measure the extra forward footprint. A segment-local term ordinal must not silently survive dictionary changes.
- Lazy exact query-time intersection with the live mask, plus live delta postings, caching per group counts only. Key includes segment/dictionary identity, live-mask and group-map version, analyzer/statistics semantics; for already-filtered rows include exact scope. A pinned reader keeps its own generation. No hidden-term logging. An all-term request can calculate missing rows if refusal/locking semantics permit it.
- Naive all-postings recount per publish, only as a worst case comparator.

## Executable scratch reproduction (JS/V8)

No real engine or source text interpreted. Single-passage files, four disjoint abstract groups; group masks model visibility, not exact product label rules. No compaction.

```js
let seed=0xd3157a;
const rand=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0};
const N=1700,V=512,G=4,steps=1000;
function mk(id){
 let len=12+rand()%37,t=new Set();
 for(let j=0;j<len;j++)t.add(Math.min(rand()%V,rand()%V));
 return {id,g:rand()%G,len,terms:[...t].sort((a,b)=>a-b)};
}
const base=Array.from({length:N},(_,i)=>mk(i)),
 post=Array.from({length:V},()=>[]),dp=Array.from({length:V},()=>new Map());
let baseVisits=0,eager=Array.from({length:V},()=>new Int32Array(G)),
 groupN=new Int32Array(G),groupL=new Int32Array(G);
for(const d of base){
 groupN[d.g]++;groupL[d.g]+=d.len;
 for(const t of d.terms){post[t].push(d);eager[t][d.g]++;baseVisits++;}
}
let current=new Map(base.map(d=>[d.id,d])),delta=new Map(),dead=new Set(),
 cache,stale=new Map(),bad=0,countsChecks=0,scopeChecks=0,staleMismatch=0,
 peak=0,fullRequests=0,visits=0,fullVisits=0,forwardWork=0,deltaCount=0;
let by={hot:{queries:0,lazy:0,eagerWhole:0,forward:0},
 mixed:{queries:0,lazy:0,eagerWhole:0,forward:0},
 wide:{queries:0,lazy:0,eagerWhole:0,forward:0}};
function compute(t){
 if(cache.has(t))return cache.get(t);
 let row=new Int32Array(G);
 for(let d of post[t]){visits++;if(!dead.has(d.id))row[d.g]++;}
 for(let d of dp[t].values()){visits++;row[d.g]++;}
 cache.set(t,row);peak=Math.max(peak,cache.size);return row;
}
function test(t,scope){
 let row=compute(t),ref=new Int32Array(G);
 for(let d of current.values())if(d.terms.includes(t))ref[d.g]++;
 countsChecks++;
 if(row.some((v,g)=>v!==ref[g])||eager[t].some((v,g)=>v!==ref[g]))bad++;
 if(scope){
  for(let mask=0;mask<16;mask++){
   let a=0,b=0;
   for(let g=0;g<G;g++)if(mask>>g&1){a+=row[g];b+=ref[g];}
   scopeChecks++;if(a!==b)bad++;
  }
  if(stale.has(t)&&stale.get(t).some((v,g)=>v!==ref[g]))staleMismatch++;
  if(!stale.has(t))stale.set(t,row.slice());
 }
}
for(let i=0;i<steps;i++){
 let id=rand()%N,op=rand()%4,prior=current.get(id),prevDelta=delta.get(id);
 let before=forwardWork;dead.add(id);
 if(prior){
  groupN[prior.g]--;groupL[prior.g]-=prior.len;
  for(let t of prior.terms){eager[t][prior.g]--;forwardWork++;}
 }
 if(prevDelta){
  for(let t of prevDelta.terms){dp[t].delete(id);deltaCount--;}
  delta.delete(id);
 }
 let d=op===0?null:op===1&&prior?{...prior,g:(prior.g+1+rand()%(G-1))%G}:mk(id);
 if(!d)current.delete(id);
 else{
  current.set(id,d);delta.set(id,d);groupN[d.g]++;groupL[d.g]+=d.len;
  for(let t of d.terms){dp[t].set(id,d);deltaCount++;eager[t][d.g]++;forwardWork++;}
 }
 cache=new Map();
 let str=i<400?"hot":i<800?"mixed":"wide",qn=str==="hot"?8:str==="mixed"?4:1;
 let pre=visits;fullVisits+=baseVisits+deltaCount;
 by[str].eagerWhole+=baseVisits+deltaCount;by[str].forward+=forwardWork-before;
 let n=new Int32Array(G),l=new Int32Array(G);
 for(let d of current.values()){n[d.g]++;l[d.g]+=d.len;}
 if(n.some((v,g)=>v!==groupN[g])||l.some((v,g)=>v!==groupL[g]))bad++;
 for(let q=0;q<qn;q++)test(str==="hot"?rand()%12:rand()%V,true);
 if(str==="wide"&&i%10===0){fullRequests++;for(let t=0;t<V;t++)test(t,false);}
 by[str].queries+=qn;by[str].lazy+=visits-pre;
}
console.log({N,V,G,steps,baseVisits,fullRequests,countsChecks,scopeChecks,bad,
 staleMismatch,peak,visits,fullVisits,forwardWork,by,
 finalDelta:delta.size,finalTombstones:dead.size});
```

## Observed results

1,700 initial files, 1,000 edits/deletions/relabels/replacements, 15,240 evaluated term rows, 80,000 scoped comparisons, 1,000 group count/length comparisons: zero discrepancies against fresh map counts and eager counters. Deliberately wrong term-only cross-generation cache disagrees on 4,280/5,000 queried rows. Initial 48,432 inverted entries; final 573 live delta records and 762 marked base IDs, no fold. Largest lazy table 512 rows (full profile).

| Workload | Asked rows | Lazy posting visits | Naive whole recount visits each publish | Eager incidence add/subtract |
| --- | ---: | ---: | ---: | ---: |
| Hot | 3,200 | 478,149 | 20,999,538 | 19,710 |
| Mixed | 1,600 | 185,056 | 23,694,110 | 18,932 |
| Wide/profile | 200 plus 20 profiles | 1,291,393 | 12,696,443 | 9,622 |
| Total | 5,000 plus profiles | 1,954,598 | 57,390,091 | 48,264 |

The eager method is cheaper in counted operations **if** old term incidences are already available. The naive comparator deliberately overstates efficient eager cost. These are neither times nor written bytes. Counted visits include marked base postings and matching live delta postings. Excluded: reading/storing forward records, decoding, actual CPU/memory allocation and locking, serialization, waiting list, filesystem metadata, fsync, compaction, scoring and query application. No held-out data or engine build. Do not infer a ship decision.

## Next gate

Reproduce, measure the actual section sizes, and model HYP-2 2a/2c with multiple passages, titles/filename fields, exact group scopes, repeat edit, removed/re-added identity, large files, ACL changes, compaction/reopen and stale-cache plants. Compare old-incidence lookup costs, extra forward storage if needed, lazy and eager count work, cold/warm workloads, full profiles, fold cost, waiting and state, total bytes and retention. Prove fresh answer equality and the crash oracle before changing format; HYP-2's five-times text-byte gate and below-three-times stop remain unchanged. A model cannot approve one-way migration, relax corrupted-snapshot refusals, or change the maintainer's pending decisions. If eager is cheap enough, choose it. Only pursue lazy if measured resource/correct-answer cost warrants it.
