# Bounded complementary evidence packing

27 December 2026. Proposed research; no product change. Baseline read: `81cda767a99a5f5ed0216f752a2a432c485d0957`; subsequent independent reply [S8-T43](../../../tasks/S8-T43.md) on main `94814feabbc0efb0b1adfc2398eefcaf91a1e0ef`. [Original review and test details](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8123802277).

## Question

Can a model-optional planner pack different required facts more efficiently than individually ranked passages, given a small candidate set, exact wire costs and declared evidence requirements? S6-T82 observed a useful neighbor candidate after its measurements; S6-T83's eighteen weak-match proxies missed the gate. Neither establishes that declared evidence slots work on the real task.

Prior art: [budgeted maximum coverage (Khuller, Moss, Naor, 1999)](https://doi.org/10.1016/S0020-0190(99)00031-9), [SetR (ACL 2025)](https://aclanthology.org/2025.acl-long.861/) and [HALT (Findings EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.343/). No novelty claim for set cover, dynamic programming or stopping. The design already holds host-declared goals, states and a greedy choice. The exploratory additions are explicit per-candidate labels and a bounded exact solver.

## Algorithm and proof

Given m independent required slots, a candidate's bitmask M records slots whose witness it contains, and c is its nonnegative additive wire cost. Use only authorized, fresh candidates. From the previous state table D, update D'[s | M] = min(D'[s | M], D[s] + c), retaining the old entry as the not-chosen case. Initialize D[0]=0. Discard states over budget; maximize covered slot count, then minimize cost, then deterministic tie. Backtrack selected records.

Any subset either uses the last candidate or does not. A greater cost for the same mask cannot improve any remaining extension, as costs add and masks combine by OR. Induction gives the exact optimum on the finite candidate set and under that objective. Time O(n*2^m), scalar state O(2^m), additional bounded recovery storage. This does not solve arbitrary nonadditive costs, distinct-source independence, mutually exclusive choices or uncertain entailment. Greedy ratio is an important simpler baseline: budget 8, A={1,2} costs 3, B={1,3} costs 4, C={2,4} costs 4; greedy starts A and covers 3, B+C covers 4.

## Executable scratch reproduction

The following is the independently run algorithm and invented generator (JavaScript in V8; Node also supports the language features). Its use of ASCII makes serialized character length equal to wire bytes for this test only. It is not a Search Simpli benchmark.

```js
const runs=2000,m=6,n=12;
let seed=0x51a7e5;
const rng=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0};
const pop=x=>{let n=0;while(x){x&=x-1;n++}return n};
const full=(1<<m)-1,base=JSON.stringify({evidence:[]}).length;
function compare(a,b){return pop(a.mask)-pop(b.mask)||b.cost-a.cost}
function make(stratum) {
 const all=[],budget=420+rng()%481;
 for(let i=0;i<n;i++){
  let mask=0;
  if(stratum==="duplicate"&&i<7)mask=1;
  else{mask=1<<(rng()%m);if(rng()%4===0)mask|=1<<(rng()%m)}
  let item={source:"doc-"+i,generation:1,start:0,end:0,text:"x".repeat(20+rng()%181)};
  item.end=item.text.length;
  let visible=rng()%17!==0,fresh=rng()%13!==0;
  all.push({i,mask,item,visible,fresh,cost:JSON.stringify(item).length+1});
 }
 return {cands:all.filter(c=>c.visible&&c.fresh),budget,cap:budget-base+1};
}
function prefix(cs,cap){
 let a={mask:0,cost:0,items:[]};
 for(const c of cs)if(a.cost+c.cost<=cap){
  a.mask|=c.mask;a.cost+=c.cost;a.items.push(c);
 }
 return a;
}
function greedy(cs,cap){
 let a={mask:0,cost:0,items:[]};
 while(true){
  let best=null,score=0;
  for(const c of cs){
   let gain=pop(c.mask&~a.mask);
   if(a.cost+c.cost<=cap&&gain/c.cost>score){score=gain/c.cost;best=c;}
  }
  if(!best)break;
  a.mask|=best.mask;a.cost+=best.cost;a.items.push(best);
 }
 return a;
}
function dp(cs,cap){
 let states=new Map([[0,{mask:0,cost:0,items:[]}]]),steps=0,peak=1;
 for(const c of cs){
  for(const old of [...states.values()]){
   steps++;
   let mask=old.mask|c.mask,cost=old.cost+c.cost;
   if(cost<=cap&&(!states.has(mask)||cost<states.get(mask).cost))
    states.set(mask,{mask,cost,items:[...old.items,c]});
  }
  peak=Math.max(peak,states.size);
 }
 let best=states.get(0);
 for(const a of states.values())if(compare(a,best)>0)best=a;
 return {...best,steps,peak};
}
function brute(cs,cap){
 let best={mask:0,cost:0};
 for(let s=0;s<1<<cs.length;s++){
  let mask=0,cost=0;
  for(let j=0;j<cs.length;j++)if(s>>j&1){mask|=cs[j].mask;cost+=cs[j].cost;}
  if(cost<=cap&&compare({mask,cost},best)>0)best={mask,cost};
 }
 return best;
}
const stats={};let discrepancy=0,bruteCases=0,bad=0,peak=0,steps=0;
for(const stratum of ["duplicate","mixed"]){
 let row={cases:runs/2,possibleFull:0,prefix:{full:0,coverage:0,cost:0},
  greedy:{full:0,coverage:0,cost:0},dp:{full:0,coverage:0,cost:0},
  dpBeatsPrefix:0,dpBeatsGreedy:0};
 for(let i=0;i<runs/2;i++){
  let {cands,budget,cap}=make(stratum);
  let a=prefix(cands,cap),b=greedy(cands,cap),c=dp(cands,cap);
  if(i<500){bruteCases++;if(compare(brute(cands,cap),c)!==0)discrepancy++;}
  if(c.mask===full)row.possibleFull++;
  if(pop(c.mask)>pop(a.mask))row.dpBeatsPrefix++;
  if(pop(c.mask)>pop(b.mask))row.dpBeatsGreedy++;
  for(let [name,x] of [["prefix",a],["greedy",b],["dp",c]]){
   let actual=JSON.stringify({evidence:x.items.map(y=>y.item)}).length;
   if(actual>budget||x.items.some(z=>!z.visible||!z.fresh))bad++;
   row[name].full+=x.mask===full?1:0;
   row[name].coverage+=pop(x.mask);row[name].cost+=actual;
  }
  peak=Math.max(peak,c.peak);steps+=c.steps;
 }
 stats[stratum]=row;
}
console.log({runs,bruteCases,discrepancy,bad,peak,meanTransitions:steps/runs,stats});
```

## Observed results

| 1,000 workloads each | Rank-fill complete / covered slots | Greedy complete / covered slots | DP complete / covered slots |
| --- | ---: | ---: | ---: |
| Duplicate-heavy (generated rank favors repeats) | 0 / 1,173 | 10 / 3,731 | 10 / 3,753 |
| Mixed | 11 / 3,305 | 194 / 4,753 | 213 / 4,798 |

1,000/1,000 exhaustive comparisons equal; all 6,000 packs fit bytes and filtered eligibility, peak 64 states, mean 88.7865 transitions. DP covers more slots than greedy in 67/2,000. No engine run or held-out corpus. These are toy work units, not latency, and labels are supplied without needing to discover evidence.

S8-T43 independently reproduced these counts and added stronger controls: rank-order fill skipping zero marginal gain covers 3,310 and 3,884 slots, greedy covers 3,731 and 4,753. Randomizing rank order improves naive fill and shows much of the apparent win depends on labels and ranking order. Exactness contributes little on this toy. Use all these baselines rather than marketing the large gap to ordinary rank fill.

## Proposed next experiment

Host-only, no new file format. VQ-385 and VD-84 govern independently written fresh cases with exact source spans, long passages and neighboring chunks, no-answer questions whose terms are all present, conflicting/superseded notices, hidden/deleted documents. Include real caller-supplied labels separately from a gold-label oracle ceiling; labeling is itself work. Compare rank-fill, labeled rank-fill, top-one/two neighbors, greedy + best-single, exact DP; same candidate pool and actual byte/token budget. Preserve contradictory roles separately, unknown labels stay unknown, and count copies as one witness where independence is required.

Bounded opt-in test ceiling: m<=8 and n<=64, 16,384 transitions maximum plus recovery, hard wire budget including escaping/metadata, final serialization validation. A candidate can be an atomic original-source bundle with verified locators and additive cost; overlapping bundles or model-rendered token costs may not be additive, so do not claim optimality there. A first result may not silently override strict budget; report omission. No claim that a witnessed slot proves an answer true or establishes corpus-wide absence. Report quality, complete evidence span recall and total cost per correctly grounded answer against the best cheap arm. If greedy or neighbors match it, prefer the simpler method. The maintainer decides whether anything is built.
