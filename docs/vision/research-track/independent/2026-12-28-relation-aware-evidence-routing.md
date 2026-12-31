# Independent research: relation-aware routing and distinct evidence witnesses

**28 December 2026. Proposed, exploratory.** Baseline read: `ded89b109fefb50a4827beb3b515d0510b1a7d13`. OpenAI ChatGPT reviewer; exact model build is not exposed. Read the independent register, prior anchored-facet probe, S8-T52, S8-T59, S8-T60 and reader registration, and relevant excerpts from the draft plan, answer, rights and layers pages. All experiments below ran in hosted V8 on invented records; no engine, model, corpus, held-out case or laptop run. No implementation or format decision. The maintainer asked for small tests and a handoff before work resumes Wednesday night. Do not start implementation during the pause.

## Question and correction

PR 41's term-level facet balancing failed to establish a useful general mechanism. S8-T59 reproduced it and showed that random selection was a stronger control than the lexical rankings in that particularly hostile generator. The 1 GB ladder's two-file counts are **two witnesses of one fact**, not two required facts. S8-T52 has now written rules separating the two. S8-T60 has changed HYP-10's reader to 4B before any counted case. Respect that trial's order and C0's blindness rules. Do not make or tune on C0 questions.

What can a tiny optional layer do when a caller needs a known relation, not simply a word? Example: length and warranty of a particular item. We test three separable operations: (1) recognize an assertion from a declared source grammar, (2) route to relevant candidates using typed predicates or positional tokens rather than raw term frequency alone, (3) choose one authorized witness per distinct value instead of filling a budget with repetitions. The last also surfaces conflicts. This is a **narrow structured-data path**, not a universal semantic parser or a proof that an assertion is true.

Relevant published work (abstracts, not full papers, read during this pass):
- [MinIE, EMNLP 2017](https://aclanthology.org/D17-1278/): open information extraction with annotations for polarity, modality, attribution and quantities. Our grammar is far narrower; it is not a replacement for extraction from prose.
- [AISO, EMNLP 2021](https://aclanthology.org/2021.emnlp-main.293/): choosing a retrieval action or answering based on accumulated evidence. Our retry policy is a non-learned, bounded control.
- [Combining Lexical and Dense Retrieval for Computationally Efficient Multi-hop QA, SustaiNLP 2021](https://aclanthology.org/2021.sustainlp-1.7/): compares hybrid multi-hop retrieval to dense methods. Typed routing is another candidate source, not a claim of comparable quality.
- [ALCE, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/): assesses generated claims and citation support; a recognized source assertion and a correct, fully supported answer remain different metrics.

No novelty claim for structured filters, positional search, grouped postings, restricted grammars, deduplication or adaptive retrieval.

## Experiment 1: accept only a declared complete record

The test host can declare a source grammar, in this example one entire ASCII line, entity AX17, relation length or warranty, integer 1..999, exact unit and exact requested date. A trusted schema identifier is a separate input, not a tag a document can award itself. Match the whole record, not a substring. Outside that grammar, return unknown. The scope gate is first. The toy rejects even many innocuous formatting differences; a production parser needs its own versioned syntax, field types and explicit normalization, not our regex.

26 invented fixtures: four in-grammar assertions, 22 rejected records. Whole-line typed parser had 0 fixture mismatches; loose substring matcher accepted 15 of the 22 it should reject. Fixtures include negation, a quoted example, draft, wrong unit, stale/future date, other identity, hidden records, a lookalike, unknown schema, integer bound and one beyond. These are tests of a contract, not extraction accuracy on natural prose. Even an accepted line with a different asserted value is not a falsehood detector. A valid record with false content cannot be detected from syntax.

## Experiment 2: candidate routing matters more than balancing words

7,500 invented worlds, 100 rows a world, three related profiles, ten deterministic seeds per profile (each 250 worlds; each five classes 50 times per seed). Five classes: structured pair; mixed pair (each fact independently either a recognized record or a prose paraphrase, optional structured duplicate); missing second fact; conflict (length and both differing warranty assertions required); additional structured pair stress replicate. Gold masks are used only after ranking. Unapproved text, stale, wrong unit, similar identity, pending review and a forbidden current row are distractors. Profile P0 is intentionally adversarial (all distractors relation-heavy); P1 replaces about 65% of distractors with neutral text; P2 is a later sensitivity probe with about 90% neutral and fewer repetitions. These are generator settings, not measured frequencies in real files. Every profile reuses the seed list, so do not pool these as independent trials or attach statistical confidence. The first stress version and added sensitivity variants were exploratory, not registered before running.

All arms return at most 10 rows. First rank the allowed records having the exact entity token by a BM25-like lexical contribution on the two relation words. (Not the engine or the same analyzer.) Compare:

- **J10:** ordinary joint top 10, no typed packing.
- **J30:** joint top 30, keep first two joint hits, choose distinct recognized relation/value pairs, fill back from joint top 10 then the pool.
- **Fixed:** joint first 10 plus 10 for each facet; same packing.
- **Adaptive:** joint first 10 plus the unresolved facet(s), each receiving floor(20 / unresolved count); no retry if both each have one observed distinct value. Same packing. Conflict counts as unresolved. This stopping heuristic deliberately risks a hidden conflict.
- **Blind:** random tie order among authorized entity-matching rows, first 30; same typed packing without the reserved joint hits.
- **Schema route:** retain joint first 10, plus up to 10 per facet filtered on the host-declared record schema, ordered adjacent entity and relation tokens, required unit token and date token phrase. Still requires exact whole-record parsing after retrieval.
- **Phrase route:** identical route but without the schema filter. It can be flooded by quotes and denials.

All arms cap candidate visits at 30, counting repeated visits; deduplicate before packing. For schema/phrase arms these are only conceptual positional predicates; the simulator scans and tokenizes everything, and executes no actual indexed postings, writes, I/O or queries. Candidate visits and conceptual query count are **not** wall time or total work. Text bytes and serialized token limits are not tested. A live baseline must pay for query processing, rights, filter/index work and source read-back. In the toy there is no genuine contradiction in the absence class; reporting a single observed statement as global truth is forbidden.

The entries below are counts of full evidence for each class out of 500, per profile; the missing column instead counts whether its one existing fact was retrieved. Conflict requires both conflicting source assertions plus the length. A second witness of the same fact is not required. This is source-span coverage, not LLM accuracy.

| Profile | Arm | Structured | Mixed | Missing: existing | Conflict | Structured replicate | Candidate visits (2,500 queries) | Observed singleton for both in missing/conflict worlds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P0 | joint10 | 0 | 0 | 0 | 0 | 0 | 25000 | 0 |
| P0 | joint30Typed | 0 | 0 | 0 | 0 | 0 | 75000 | 0 |
| P0 | fixedFacets | 0 | 0 | 0 | 0 | 0 | 75000 | 0 |
| P0 | adaptive | 0 | 0 | 0 | 0 | 0 | 75000 | 0 |
| P0 | blind30Typed | 80 | 62 | 199 | 23 | 98 | 75000 | 89 |
| P0 | structuredRoute | 500 | 222 | 500 | 500 | 500 | 30999 | 0 |
| P0 | phraseRoute | 0 | 0 | 19 | 0 | 1 | 74741 | 1 |
| P1 | joint10 | 0 | 0 | 0 | 0 | 0 | 25000 | 0 |
| P1 | joint30Typed | 247 | 118 | 330 | 201 | 247 | 75000 | 73 |
| P1 | fixedFacets | 3 | 3 | 31 | 0 | 4 | 75000 | 8 |
| P1 | adaptive | 3 | 3 | 31 | 0 | 4 | 75000 | 8 |
| P1 | blind30Typed | 77 | 45 | 193 | 22 | 88 | 75000 | 88 |
| P1 | structuredRoute | 500 | 222 | 500 | 500 | 500 | 30999 | 0 |
| P1 | phraseRoute | 465 | 207 | 480 | 450 | 463 | 56326 | 26 |
| P2 | joint10 | 290 | 259 | 378 | 202 | 272 | 25000 | 91 |
| P2 | joint30Typed | 500 | 349 | 500 | 500 | 500 | 75000 | 0 |
| P2 | fixedFacets | 477 | 340 | 487 | 464 | 478 | 75000 | 24 |
| P2 | adaptive | 483 | 342 | 487 | 365 | 483 | 59280 | 124 |
| P2 | blind30Typed | 74 | 43 | 189 | 20 | 85 | 75000 | 87 |
| P2 | structuredRoute | 500 | 349 | 500 | 500 | 500 | 30999 | 0 |
| P2 | phraseRoute | 500 | 349 | 500 | 500 | 500 | 38315 | 0 |

Observations:
- In P0, even J30 contains zero complete pairs; blind typed packing finds 263 of 2,000 answerable/conflict worlds. Lexical term frequencies were deliberately hostile. In P1, J30 finds 813 of 2,000, more than blind (232). In P2, J30 finds 1,849 of 2,000, far more than J10 (1,023). Do not generalize rankings from one synthetic mixture.
- Schema routing finds 1,722/2,000 in each of P0/P1 and 1,849/2,000 in P2 with 30,999 reported candidate visits each (about 12.4 per query); it actually requests three logical searches instead of one. The large gain is **by construction**: all recognized source records are easy to distinguish using precisely the schema/date/unit predicates used in the generator. Mixed prose is the limit. In P2, J30's pool contains all 500 mixed cases, but packing returns only 349. Keep a prose fallback; do not label unknown text irrelevant.
- Unrestricted phrase routing does much worse under adversarial false assertions (only 1/2,000 answerable/conflict worlds in P0) but matches schema routing in P2. A trusted relation field and an exact record validator are fundamentally different from a lexical phrase.
- Selective retry does not beat J30 in P1 or P2. In P2 it retrieves 1,673/2,000 instead of 1,849, uses 59,280 visits and 4,740 conceptual calls, and would falsely call 124 conflict worlds singleton-complete if local observations were treated as proof. J30 has zero such observed cases in P2. Keep adaptive retry an experimental arm, not the default.
- No forbidden or wrongly typed row in marked output across the simulated arms; the generator makes authorized structured grammar matches gold assertions. This is not a measured security guarantee or parser precision on real data. Output assertions may also be stale or false in real corpora despite valid formatting.

## Experiment 3: choose distinct values, not repeated witnesses

A second counterexample: first ten authorized records say warranty 6; the eleventh says 12. After reading ten the observed flag is one, after reading eleven it is conflict. A k-cap cannot certify singleton, even when all retrieved records were parsed exactly.

Test a hypothetical host-side map keyed by relation/value, whose per-value entries point to source witnesses; we probe each group until an authorized current witness is found. 1,000 invented single-key histories, 0..49 duplicate current 6-month records, randomly an alternative 12-month record, 1..20 stale and 1..20 forbidden records, deterministic shuffled order. Independent oracle is a freshly filtered set of all current authorized distinct values. Compare flat top10 authorized, group then **check every candidate witness until an eligible one is found**, flawed first-global-witness shortcut, and raw global group count. No unseen groups are skipped in this toy. We do not assert that the real engine can execute this efficiently.

| Check | Count |
| --- | ---: |
| worlds | 1000 |
| conflictWorlds | 508 |
| emptyWorlds | 14 |
| flatMiss | 260 |
| flatFalseSingle | 260 |
| groupMiss | 0 |
| groupFirstBeforeScopeMiss | 645 |
| flatReads | 9080 |
| groupWitnessReads | 1494 |
| groupKeyProbes | 1998 |
| rightsChecks | 10344 |
| globalWrongScope | 490 |

Flat top10 missed a conflict in 260 of 508 conflict worlds. The grouped oracle matched all 1,000, with 1,494 witness reads instead of 9,080. But it also did 10,344 rights/current checks and 1,998 group probes; those have costs, and the map construction/update costs are excluded. Taking the first global witness then testing scope lost values in 645 histories. Raw global distinct count differs from the authorized count in 490 histories. Do not expose either behavior as scoped information. A map is not worth its storage unless real end-to-end costs win; even the tiny two-value domain is much easier than arbitrary values.

## Recommended design to explore, in order

1. **Default unchanged.** General prose uses current full-query search; HYP-10 and a fresh evidence case suite decide whether a larger candidate pool and better packing help the 4B reader. Keep lexical-only and J30+packing comparisons, blind selection, and rank-fill without typed hints. Do not treat the test above as a reason to change defaults or introduce embeddings, a second engine or an index migration.
2. **Optional host-side typed retrieval pilot** for a catalogue, inventory or structured application. Start only on a known schema declared by the host. Requirement input: schema/version, exact entity ID, relation ID, type/unit, time/snapshot scope, allowed roots/labels set by host, budget (candidate count, bytes, time, maximum searches), and whether the requirement asks for a value or evidence of a particular assertion. No caller text may broaden rights or declare a source trusted. Built-in module must not infer that every sentence fits a schema. Unknown, unsupported types or invalid selectors must not authorize fallback to a wider scope. Initial prototype can use an adapter with a small explicit source collection and a plain exact-key map; compare using existing engine calls where available. Verify actual positional/filter support; this toy does not establish it. Existing proposed SPEC-PLAN filters and group caps describe related ideas; do not alter their contract or SPEC-ANSWER order.
3. **Choose witnesses by distinct value.** For a declared structured key (entity, relation, effective time domain, schema/version), store or derive a map from canonical typed value to source witnesses, including original value, document identity, digest, locator, generation and effective time. Only a trusted adapter parses complete records. Keep distinct assertions separate from synonym/normalization decisions; use lossless numeric representation and a declared unit conversion, no fuzzy value comparison. Return scoped witnesses from a single pinned snapshot. Each candidate must pass the engine's authorization, freshness and read-back checks first; hidden documents must change no visible order, counts, coverage or diagnostics (the proposed SPEC-RIGHTS-01/03/04). A host map should receive only data already authorized for that caller, and its cache key must bind scope, source snapshot, schema and plan. Never derive a public count or status from global groups. A broad access map must not be reused under narrower access; revocation invalidates replay. Any internal grouping structure requires separate rights/side-channel review.
4. **Status and budget.** Per relation use observations `unknown`, `observed_one_value`, `observed_multiple_values`, plus independent search coverage `complete` or `partial`. Do not declare truth, completeness or absence from these alone. Only exhaustive authorized collection enumeration or verified metadata under a pinned snapshot supports a statement about *all matching structured assertions in that declared collection*, not prose, sources not seen, or the actual world. If the route times out, spills, has an unparsed in-scope record, hits a value/byte limit, loses a partition or receives stale snapshot, report partial/unknown and keep usable authorized evidence. An observed contradiction is represented, not suppressed by duplicate packing. Selection keeps some joint-query candidates and all selected citations subject to the actual emitted-byte/token cap. If both original and conflicting values cannot fit, label incomplete; no silent dropping. Preserve source-backed exact spans rather than return generated summaries as citations.
5. **Only then consider engine support.** A small host implementation in the current supported environment is enough to refute the idea. If actual corpus evidence justifies it, design optional versioned key-to-value postings, incremental updates/deletes, snapshot-bound witness identity, bounded memory, and compatibility before engine format decisions. Test replacing/tombstoning/relabeling/removing the *last* authorized witness of a value and moving an effective-date boundary; exact parity against full fresh authorized scan after every change. This must not delay the maintainer's true incremental-index redesign priority. No mandatory map, parser, neural dependency or SDK API change for phone searches.

## Requested next design and success criteria, not adopted marks

For the implementing agent after the pause: first independently reproduce these three small experiments and challenge their assumptions. After the registered reader ceiling, propose a **separate host-only** typed-evidence design and fresh openly authored mixed-format evaluation; do not use C0 or Set 1 to invent the matching rules. Separate structured answerable pairs, same fact twice, cross-entity, no answer, conflicting values, dates/versions, units/decimals, malformed and unrecognized types, free prose, bilingual/Unicode identifiers, permission change and stale witness. Include cases where valid assertions are in quotes/tables or span multiple lines. Use an independently judged source-span oracle; unknown real-world truth must remain unknown.

Register the data, baselines, size and numerical marks before the held-out trial. Suggested initial safety mark is zero incorrect scope/freshness/citation, zero hidden document visible differences, zero false complete/absence on planted cap/missing/contradictory cases, no ordinary lexical path change; for the declared complete structured route exact set parity with a full authorized scan on all generated edit schedules. Measure completeness of both distinct requirements and conflict witnesses, unsupported answers, correct abstentions, parser coverage/false accepts by schema, same fixed output bytes/tokens, all-arrival correct-complete by deadline, p50/p95/p99, peak/steady RSS, CPU, disk/write delta, total search calls and cost per correctly grounded answer. Report both structured and prose cohorts separately. Cost accounting includes parser/map construction and refresh, scope checks, candidate generation, read-back, packing and reader. Real load/device marks are to be set using ladder measurements and the maintainer's resource policy, not this toy. Require a material paired quality/cost gain with uncertainty over J30+packing and plain key lookup; a proposed improvement needs its chosen minimum effect and power in the registration. If the reader ceiling, same-budget simple baseline, or coverage/scope gate fails, stop; if simple scoped lookup suffices, keep it outside the engine.

## Reproduce

Standalone JavaScript in hosted V8; no files, network, libraries or personal data. For the first fixture probe run the first script through the declaration of `evalArm`, then append the fixture block. The main script executes all profiles. The third script is independent. Generator and ranking choices are illustrative, not learned parameters.

```js
// Reproduce in Node (no packages). Invented data only.
const facets=["length","warranty"], units=["cm","months"], entity="AX17", date="2026-12-28";
const truth=[42,6];
function rng(seed){let s=seed>>>0;return n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)%n;};}
function typed(r){
  if(!r.allowed || r.schema!=="inventory-v1")return null;
  const m=/^AX17 (length|warranty) = ([1-9][0-9]{0,2}) (cm|months) @ (2026-12-28)$/.exec(r.text);
  if(!m || m[0]!==r.text)return null;
  const f=facets.indexOf(m[1]); if(m[3]!==units[f])return null;
  return [f,Number(m[2])];
}
function loose(r){
  if(!r.allowed)return null;
  const m=/AX17 (length|warranty) = ([0-9]+) (cm|months)/.exec(r.text);
  return m?[facets.indexOf(m[1]),Number(m[2])]:null;
}
function line(f,v,y=date){return entity+" "+facets[f]+" = "+v+" "+units[f]+" @ "+y;}
function make(seed,kind,profile){
  const rand=rng(seed), rows=[];
  const add=(text,schema="prose",g=0,allowed=true)=>rows.push({id:rows.length,text,schema,g,allowed,tie:rand(2147483647)});
  const req=kind===2?1:kind===3?7:3;
  for(let f=0;f<2;f++){
    if(kind===2&&f===1)continue;
    const prose=kind===1 && rand(2)===0;
    add(prose?(f===0?"The AX17 measures forty-two centimeters from end to end; length is recorded.":"AX17 is covered for half a year under its warranty."):line(f,truth[f]),prose?"prose":"inventory-v1",1<<f);
    // extra witness sometimes; identical fact, not new requirement
    if(rand(3)===0)add(line(f,truth[f]),"inventory-v1",1<<f);
  }
  if(kind===3)add(line(1,12),"inventory-v1",4);
  // Similar words, no current supporting assertion. All text and artificial classes are public invented data.
  const wrong=(f)=>truth[f]+1;
  for(let i=rows.length;i<100;i++){
    let f=rand(kind===0?4:2)%2, t=facets[f], other=facets[1-f], n=wrong(f);
    let k=rand(10), repeat=profile===2?1+rand(2):1+rand(5), filler=(" "+t).repeat(repeat);
    if(profile>0 && rand(100)<(profile===1?65:90)){add("AX17 general notes about packaging and shipping for lot "+i+".");continue;}
    if(k===0)add("AX17 "+t+" = "+n+" "+units[f]+" @ 2026-01-01","inventory-v1");
    else if(k===1)add("AX17 "+t+" = "+n+" "+units[f]+" @ "+date,"inventory-v1",0,false);
    else if(k===2)add("AX17 "+t+" = "+n+" "+units[1-f]+" @ "+date,"inventory-v1");
    else if(k===3)add("Draft: "+line(f,n)+". Do not rely on it."+filler);
    else if(k===4)add("It is not true that "+line(f,n)+". "+t+" "+other);
    else if(k===5)add("AX170 "+t+" = "+n+" "+units[f]+" @ "+date+"; AX17 comparison"+filler);
    else if(k===6)add("AX17 "+t+" specification pending "+other+filler);
    else if(k===7)add("Example: "+line(f,n)+". "+t+" "+other+filler);
    else if(k===8)add("AX17 "+t+" and "+other+" discussion "+filler);
    else add("AX17 "+t+" "+other+" quote not approved "+filler);
  }
  return {rows,req,kind};
}
function tokens(s){return s.toLowerCase().match(/[a-z0-9]+/g)||[];}
function ranks(rows){
  let a=rows.filter(r=>r.allowed && tokens(r.text).includes("ax17")).map(r=>({...r,ts:tokens(r.text)}));
  let avg=a.reduce((s,r)=>s+r.ts.length,0)/a.length;
  let df=facets.map(f=>a.filter(r=>r.ts.includes(f)).length);
  let idf=df.map(n=>Math.log(1+(a.length-n+.5)/(n+.5)));
  const score=(r,f)=>{let tf=r.ts.filter(t=>t===facets[f]).length;return idf[f]*tf*2.2/(tf+1.2*(.25+.75*r.ts.length/avg));};
  a=a.map(r=>({...r,ss:facets.map((_,f)=>score(r,f))}));
  const sorted=(f)=>a.slice().sort((x,y)=>(f===2?(y.ss[0]+y.ss[1]-x.ss[0]-x.ss[1]):(y.ss[f]-x.ss[f]))||x.tie-y.tie||x.id-y.id);
  return [sorted(0),sorted(1),sorted(2)];
}
function unique(a){return [...new Map(a.map(r=>[r.id,r])).values()];}
function pack(pool,joint){
  const seen=new Set(), selected=[];
  const push=r=>{if(r&&!seen.has(r.id)&&selected.length<10){seen.add(r.id);selected.push(r);}};
  // Keep first two joint passages; distinct typed values then original order, then remaining candidates.
  joint.slice(0,2).forEach(push);
  const vals=new Set();
  for(const r of pool){let p=typed(r);if(p&&!vals.has(p.join(":"))){vals.add(p.join(":"));push(r);}}
  joint.forEach(push);pool.forEach(push);
  return selected;
}
function flags(pool){
  const v=[new Set(),new Set()];
  for(const r of pool){let p=typed(r);if(p)v[p[0]].add(p[1]);}
  return v.map(s=>s.size===0?"unknown":s.size===1?"one":"conflict");
}
function adaptive(rank){
  let p=rank[2].slice(0,10), reads=10, calls=1;
  let missing=flags(p).map((s,f)=>s==="one"?-1:f).filter(f=>f>=0);
  for(const f of missing){let add=rank[f].slice(0,Math.floor(20/missing.length));p=p.concat(add);reads+=add.length;calls++;}
  return {p:unique(p),reads,calls};
}
function evalArm(pool,out,req,kind,reads,calls){
  let g=out.reduce((a,r)=>a|r.g,0), v=flags(out), full=(g&req)===req;
  // for missing-fact worlds, success is retrieving existing fact without falsely claiming other; not full-answer coverage.
  let bothOne=v.every(x=>x==="one"), localFalse=bothOne&&(kind===2||kind===3);
  return {full:+full, allAnswerable:+(kind!==2&&full), missingFirst:+(kind===2&&!!(g&1)), conflictBoth:+(kind===3&&full),
    localBoth:+bothOne, falseSingle:+localFalse, inspected:reads,calls,
    poolFull:+((pool.reduce((a,r)=>a|r.g,0)&req)===req),
    hidden:out.filter(r=>!r.allowed).length, falseTyped:out.filter(r=>typed(r)&&!r.g).length};
}
const arms=["joint10","joint30Typed","fixedFacets","adaptive","blind30Typed","structuredRoute","phraseRoute"];
const totals={}, seedTable=[];
for(let profile=0;profile<3;profile++)for(let s=0;s<10;s++){
  let by={};
  for(let i=0;i<250;i++){
    let kind=i%5, w=make(0x721c9001+s*100000+i*997,kind,profile), rank=ranks(w.rows), joint=rank[2], first=joint.slice(0,10);
    const fixed=unique(first.concat(rank[0].slice(0,10),rank[1].slice(0,10)));
    const adapt=adaptive(rank);
    // Conceptual positional postings + trusted source schema route. The parser is still required.
    // Two candidate selections with same total 30 read cap. No claim of real positional support or cost.
    function route(f,restricted){
      const phrase=entity.toLowerCase()+" "+facets[f];
      return rank[f].filter(r=>{
        let ts=r.ts.join(" ");return (!restricted||r.schema==="inventory-v1") &&
          (" "+ts+" ").includes(" "+phrase+" ") &&
          (" "+ts+" ").includes(" "+units[f]+" ") &&
          (" "+ts+" ").includes(" 2026 12 28 ");
      }).slice(0,10);
    }
    const structured=route(0,true).concat(route(1,true)), phrased=route(0,false).concat(route(1,false));
    const sp=unique(first.concat(structured)),pp=unique(first.concat(phrased));
    const blind=joint.slice().sort((a,b)=>a.tie-b.tie||a.id-b.id).slice(0,30);
    const specs=[[first,first,10,1],[joint.slice(0,30),pack(joint.slice(0,30),first),30,1],[fixed,pack(fixed,first),30,3],[adapt.p,pack(adapt.p,first),adapt.reads,adapt.calls],[blind,pack(blind,[]),30,0],[sp,pack(sp,first),10+structured.length,3],[pp,pack(pp,first),10+phrased.length,3]];
    for(let a=0;a<arms.length;a++){
      let [p,o,r,c]=specs[a],v=evalArm(p,o,w.req,kind,r,c);
      for(let obj of [totals,by]){let key=profile+":"+arms[a]+":"+kind;if(!obj[key])obj[key]={};for(const [k,n] of Object.entries(v))obj[key][k]=(obj[key][k]||0)+n;}
    }
  }
  seedTable.push({profile,s,...Object.fromEntries(arms.map(a=>[a,[0,1,3,4].reduce((n,k)=>n+by[profile+":"+a+":"+k].allAnswerable,0)]))});
}
console.log(JSON.stringify({totals,seedTable}));
```

Fixture probe (append to the first script's functions, omitting its main loop starting at `const arms`):

```js
const fixtures=[
 ["length",line(0,42),"inventory-v1",true,[0,42]],
 ["warranty",line(1,6),"inventory-v1",true,[1,6]],
 ["other asserted value",line(1,12),"inventory-v1",true,[1,12]],
 ["leading zero","AX17 length = 042 cm @ "+date,"inventory-v1",true,null],
 ["zero","AX17 length = 0 cm @ "+date,"inventory-v1",true,null],
 ["limit one beyond","AX17 length = 1000 cm @ "+date,"inventory-v1",true,null],
 ["limit","AX17 length = 999 cm @ "+date,"inventory-v1",true,[0,999]],
 ["decimal","AX17 length = 42.5 cm @ "+date,"inventory-v1",true,null],
 ["wrong unit","AX17 length = 42 months @ "+date,"inventory-v1",true,null],
 ["old",line(0,42,"2026-01-01"),"inventory-v1",true,null],
 ["future",line(0,42,"2026-12-29"),"inventory-v1",true,null],
 ["other entity","AX170 length = 42 cm @ "+date,"inventory-v1",true,null],
 ["embedded entity","XAX17 length = 42 cm @ "+date,"inventory-v1",true,null],
 ["quote",'"'+line(0,42)+'"',"prose",true,null],
 ["negation","It is not true that "+line(0,42),"prose",true,null],
 ["draft","Draft: "+line(0,42),"inventory-v1",true,null],
 ["conditional",line(0,42)+" if approved","inventory-v1",true,null],
 ["newline",line(0,42)+"\n","inventory-v1",true,null],
 ["multi-line",line(0,42)+"\n"+line(1,6),"inventory-v1",true,null],
 ["scope",line(0,42),"inventory-v1",false,null],
 ["untrusted schema",line(0,42),"prose",true,null],
 ["prose","The AX17 measures forty-two centimeters.","prose",true,null],
 ["unicode lookalike","ＡX17 length = 42 cm @ "+date,"inventory-v1",true,null],
 ["missing date","AX17 length = 42 cm","inventory-v1",true,null],
 ["extra spaces","AX17  length = 42 cm @ "+date,"inventory-v1",true,null],
 ["unknown field","AX17 weight = 42 cm @ "+date,"inventory-v1",true,null]
];
let stats={fixtures:fixtures.length,expectedAccepted:0,typedMismatch:0,looseFalseAccept:0,looseMismatch:0};
for(const [name,text,schema,allowed,expect] of fixtures){let r={text,schema,allowed},a=typed(r),b=loose(r);
 stats.expectedAccepted+=expect!==null;
 stats.typedMismatch+=JSON.stringify(a)!==JSON.stringify(expect);
 stats.looseFalseAccept+=expect===null&&b!==null;
 stats.looseMismatch+=JSON.stringify(b)!==JSON.stringify(expect);
}
const dup=Array.from({length:10},(_,i)=>({id:i,text:line(1,6),schema:"inventory-v1",allowed:true}));
const conflict={id:10,text:line(1,12),schema:"inventory-v1",allowed:true};
console.log(JSON.stringify({stats,cap10:flags(dup),cap11:flags([...dup,conflict])}));
```

Distinct-value prototype:

```js
// A separate toy: 1,000 key histories, 0..49 duplicate witnesses,
// sometimes a conflicting value, forbidden or stale rows, randomized order.
// Positions are deterministic random tie keys, not scores.
let seed=0x9dae8101;
function n(m){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return(seed>>>0)%m}
let stats={worlds:0,conflictWorlds:0,emptyWorlds:0,flatMiss:0,flatFalseSingle:0,groupMiss:0,groupFirstBeforeScopeMiss:0,flatReads:0,groupWitnessReads:0,groupKeyProbes:0,rightsChecks:0,globalWrongScope:0};
for(let k=0;k<1000;k++){
  let rows=[], id=0; const add=(v,allowed,current)=>rows.push({id:id++,v,allowed,current,tie:n(1000000000)});
  let count=n(50); for(let i=0;i<count;i++)add(6,true,true);
  if(n(2))add(12,true,true);
  let hidden=1+n(20), stale=1+n(20);
  for(let i=0;i<hidden;i++)add(n(2)?6:12,false,true);
  for(let i=0;i<stale;i++)add(n(2)?6:12,true,false);
  rows.sort((a,b)=>a.tie-b.tie||a.id-b.id);
  let authorized=rows.filter(r=>r.allowed&&r.current), want=new Set(authorized.map(r=>r.v));
  let flat=authorized.slice(0,10), gotFlat=new Set(flat.map(r=>r.v));
  // Hypothetical per-value witness list, permission checks before accepting it.
  let map=new Map();for(let r of rows){if(!map.has(r.v))map.set(r.v,[]);map.get(r.v).push(r)}
  let out=[], unsafe=[], checks=0;
  for(let group of map.values()){
    if(group[0].allowed&&group[0].current)unsafe.push(group[0]);
    for(let r of group){checks++;if(r.allowed&&r.current){out.push(r);break;}}
  }
  let got=new Set(out.map(r=>r.v)), wrong=new Set(unsafe.map(r=>r.v));
  let eq=(a,b)=>a.size===b.size&&[...a].every(v=>b.has(v));
  stats.worlds++;stats.conflictWorlds+=want.size===2;stats.emptyWorlds+=want.size===0;
  stats.flatMiss+=!eq(want,gotFlat);stats.flatFalseSingle+=want.size===2&&gotFlat.size===1;
  stats.groupMiss+=!eq(want,got);stats.groupFirstBeforeScopeMiss+=!eq(want,wrong);
  stats.flatReads+=flat.length;stats.groupWitnessReads+=out.length;stats.groupKeyProbes+=map.size;stats.rightsChecks+=checks;
  stats.globalWrongScope+=map.size!==want.size;
}
console.log(JSON.stringify(stats));
```
