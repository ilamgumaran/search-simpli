# Exact local ranking without global passage renumbering

Status: Proposed independent research, 31 December 2026. Source baseline: `23385ccd9f9adc7ce554395f4e79a94fe3bf57c1` (S8-T63). No engine run, format change, held-out case, or decision. This is a narrow correctness and memory design for the pending S8-T56 incremental-update study, not another indexing format.

## Question and evidence

The current `zig/src/core/hybrid.zig` functions `candidateBefore` and `fusedBefore` break equal scores by the global document index; `searchSparseTraced` uses bounded per-channel heaps, then global channel ranks and reciprocal-rank fusion. It also reports the other channel's score even when the other channel's rank lies outside the candidate depth. `zig/src/core/apply.zig` (comment before PreviousDocuments, around line 2181) distinguishes folder-built path-ordered passages from imported JSON, which retains input order. S8-T63 explicitly notes the tie issue. `design/small-writes.md` leaves segments drawn, with exact live counts and ties; `design/several-indexes.md` puts channel joining before fusion. Neither requires a dense global-number map in the local segment case. Do not confuse this case with joining multiple independent libraries or distributed replica groups.

Can we preserve the exact observable ranking of a fresh folder build, without allocating a new corpus-sized rank table on each publication? A simple approach uses the existing bounded-heap principle, not a new semantic ranker.

Prior art:
- [Lucene 8.11.1 codec documentation](https://lucene.apache.org/core/8_11_1/core/org/apache/lucene/codecs/lucene86/package-summary.html): segment-local document numbers can change during merging. Its physical numbering is not our logical ordering contract.
- [Lucene TopDocs 10.3.2](https://lucene.apache.org/core/10_3_2/core/org/apache/lucene/search/TopDocs.html): sorted top lists and custom tie breakers are already supported; no novelty claim.
- [Cormack, Clarke, Buettcher, SIGIR 2009](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf): RRF is a rank-fusion method. Here we must reproduce the *existing engine's finite candidate-depth* semantics, not claim full-list or new relevance advantages. These sources were checked at their relevant sections/search excerpts; no comprehensive literature survey.

## Candidate and exactness argument

For one folder index, under a pinned manifest and a fixed query plan:

1. Each eligible live passage has one physical locator (immutable segment identity, local ordinal). Filter tombstones, replacement versions and the asker's scope BEFORE any candidate offer. Scores must already use the exact same scoped global counts, analyser, arithmetic order, etc. as a rebuild. A missing/invalid segment cannot be treated as an empty one.
2. Use a total logical order identical to the order a fresh rebuild would assign. For canonical folder-built segments compare the exact canonical record path by UTF-8 bytes, then the passage's rank within that file's deterministic chunk sequence. Do not assume line start is unique, or that concatenating root/path in a new way reproduces the implementation. The implementation must derive and test this key against the actual builder. For two locators in the same ordered segment, local ordinal is equivalent. If unordered/imported, require a separate compatible order key, or refuse the proposed segmented path; do not silently sort imports by path.
3. Offer (score, locator) to a single global bounded heap per channel. Compare score first. On equal scores use the above order, resolving path only when candidates are in different segments. Borrow keys from checked immutable data, not per-candidate string copies. Keep local one-segment fast path unchanged. An optional parallel arm can keep local top K in each segment, then merge under the same comparator (or stream segment survivors to the global heap).
4. Assign global channel ranks only after selection. Fuse once over the union of the two global channel prefixes, under existing binary32 operations and final logical tie key. A physical locator is sufficient to identify the same live passage in both channels; enforce uniqueness of live passage versions. Preserve cross-channel score readback and nullable ranks for results outside a channel. Never use segment number as final tie break. If a public field actually exposes numeric document index, preserve its contract or explicitly surface a compatibility decision; this proposal is not approval to omit it.

Proof: if a passage is not among its segment's first K eligible passages under a strict common total order, K eligible passages in that segment precede it globally. It cannot be in the global first K. Thus local prefix union suffices. A bounded heap of capacity K keeps that same prefix by induction on offers. If each global channel prefix and its ranks agree with a full sort, the union and rank contributions agree; the final deterministic total order then agrees. The argument does not apply to score-local statistics, replicas or global grouping/deduplication after the cutoff (K predecessors might collapse). A duplicate live version is not another valid predecessor. It proves ranking selection, not correctness of stored data, scoring or recovery.

Counterexamples: K=1, two same-score passages in interleaved segments; physical segment order can pick the path that sorts later. K=1, one segment contains a hidden high-scoring and an allowed lower-scoring passage; cap before rights filtering loses the allowed answer. Same for a deleted version. For hybrid fusion, put path A with scores (1,1) alone in segment 1, path B with (2,2) alone in segment 2. Local fusion gives both the same first ranks, and path A wins a tie; correct global ranks place B first. These small examples are independent of BM25 details.

## Bounded invented-data probe

Ran the JavaScript below in V8. Fixed xorshift seed; 32 cells = 2 passage counts (1,700 and 100,000) × 4 segment counts (1,2,8,32) × 2 artificial score distributions × 2 candidate depths (10,100). File paths interleave across segments, three passages per file except last. Each segment is kept in canonical order. Artificial live/visible flags are per passage, not a model of file-label storage. Both scores are positive integers; no claim about floating-point BM25 or cosine. A full sort by independent generator ID (assigned in canonical path/part order) is the oracle. Global bounded heap and local prefix union are compared on each channel's whole prefix and final top 10 after a toy float32 RRF. Negative controls use segment order instead of logical order or cap before filtering.

| Count | Result |
|---|---:|
| Cells | 32 |
| Any disagreement in either correct arm's channel prefixes or final top ten | 0 |
| Cells where physical segment tie order changed a channel prefix | 15 |
| Cells where capping before filtering changed a channel prefix | 9 |

Illustrative resource arithmetic at 100,000 passages, 8 segments, K=100: a dense u32 map would occupy 400,000 bytes (if one were built); the serial global heap needs 100 slots per channel, compared to 800 slots for all segment prefixes materialized concurrently. These are slot counts, not measured bytes of Zig allocations or lower bounds: sequential local selection + global selection can use 2K slots, and a real locator may be wider. Combined comparison counters in the script (both arms plus fusion) show 34,552 cross-segment tie comparisons in the 4-score case versus 270 in the wide-score case; do NOT interpret that as an individual-arm speedup. String/path I/O, scorer, list decoding, lock contention, cache, allocations and timing were not measured. Actual Zig already has an O(K) heap; the point is to keep it when adding segments rather than introduce an O(N) numbering structure. No claim of improved relevance, latency or novelty.

### Reproduce

Copy into a standalone JS file and run with Node.js or a compatible V8 shell. No downloads, project data or dependencies.
```js
let seed=173921;
function rand(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0}
function heap(k,better){let a=[];function swap(i,j){[a[i],a[j]]=[a[j],a[i]]}return {a,offer(x){if(a.length<k){a.push(x);let i=a.length-1;while(i){let p=(i-1)>>1;if(!better(a[p],a[i]))break;swap(p,i);i=p}}else if(better(x,a[0])){a[0]=x;let i=0;for(;;){let l=2*i+1;if(l>=a.length)break;let r=l+1,j=r<a.length&&better(a[l],a[r])?r:l;if(!better(a[i],a[j]))break;swap(i,j);i=j}}}}}
let cells=0, mismatch=0,badTie=0,badFilter=0, counts=[];
for(const N of [1700,100000])for(const S of [1,2,8,32])for(const profile of ["ties","wide"])for(const K of [10,100]){
 const lists=Array.from({length:S},()=>[]);let docs=[];
 for(let i=0;i<N;i++){
   let seg=rand()%S, file=Math.floor(i/3), part=i%3;
   // each file is wholly in one segment; correct segment after first passage
   if(part!==0)seg=docs[i-1].seg;
   let d={id:i, path:"r/"+String(file).padStart(6,"0")+".md", part, seg, loc:lists[seg].length, visible:rand()%5!==0,live:rand()%7!==0,s:[1+rand()%(profile==="ties"?4:1000000),1+rand()%(profile==="ties"?4:1000000)]};
   docs.push(d);lists[seg].push(d)
 }
 const eligible=d=>d.visible&&d.live;
 let cross=0, same=0, comparisons=0;
 const ord=(a,b)=>{if(a.seg===b.seg){same++;return a.loc-b.loc}cross++;return a.path<b.path?-1:a.path>b.path?1:a.part-b.part};
 const ids=a=>a.map(x=>x.id).join(",");
 const ref=[],single=[],perseg=[],wrong=[],late=[];
 for(let c=0;c<2;c++){
   const rank=(a,b)=>b.s[c]-a.s[c]||a.id-b.id;
   const better=(a,b)=>{comparisons++;return (b.s[c]-a.s[c]||ord(a,b))<0};
   const cmp=(a,b)=>better(a,b)?-1:better(b,a)?1:0;
   const h=heap(K,better);
   for(const list of lists)for(const d of list)if(eligible(d))h.offer(d);
   single.push(h.a.sort(cmp));
   const local=lists.map(list=>{let h=heap(K,better);for(const d of list)if(eligible(d))h.offer(d);return h.a});
   perseg.push(local.flat().sort(cmp).slice(0,K));
   ref.push(docs.filter(eligible).sort(rank).slice(0,K));
   wrong.push(docs.filter(eligible).sort((a,b)=>b.s[c]-a.s[c]||a.seg-b.seg||a.loc-b.loc).slice(0,K));
   late.push(lists.flatMap(list=>list.slice().sort(rank).slice(0,K)).filter(eligible).sort(rank).slice(0,K));
 }
 function fuse(ch,cmp){const m=new Map();for(const a of ch)for(let i=0;i<a.length;i++){let d=a[i];let e=m.get(d.id)||{d,f:0};e.f=Math.fround(e.f+Math.fround(1/(60+i+1)));m.set(d.id,e)}return [...m.values()].sort((a,b)=>b.f-a.f||cmp(a.d,b.d)).slice(0,10).map(x=>x.d.id).join(",")}
 const f=fuse(ref,(a,b)=>a.id-b.id);
 cells++;
 if(ref.some((r,c)=>ids(r)!==ids(single[c])||ids(r)!==ids(perseg[c]))||f!==fuse(single,ord)||f!==fuse(perseg,ord))mismatch++;
 if(ref.some((r,c)=>ids(r)!==ids(wrong[c])))badTie++;
 if(ref.some((r,c)=>ids(r)!==ids(late[c])))badFilter++;
 if(N===100000&&K===100&&S===8)counts.push({profile,cross,same,comparisons,globalHeapSlots:K,perSegmentHeapSlots:S*K,denseMapBytes:4*N});
}
console.log(JSON.stringify({cells,mismatch,badTie,badFilter,counts}));
```

## Acceptance and stopping rule for the design (proposed)

- First compare the existing single-segment heap, serial global locator heap, and per-segment prefix merge under exactly the same eligibility, scores and candidate depths. Include dense global-rank map only as a control, not presumed required. Gate: zero mismatched ordered results, score bits, ranks, citations and observable coverage against full rebuild for every tested query. Check whether publication/query interfaces expose a numeric physical rank. Compare against the same fixed-plan query, not an invented changed one.
- Include all ties at K-1, K and K+1; narrow/broad/missing terms; zero or missing vector; signed zero/nonfinite handling as specified; both channels, channel score readback, filename/content/both, complete file updates, empty files, roots and labels hidden, last visible witness removed, occupied destination rename, first path inserted/deleted, changed labels and analyzer/cutter identity. Include Tamil UTF-8, Unicode normalization/case, prefix-sharing paths, overlapping or equal line ranges, unusual root names, and imports with non-path input sequence. Test multi-segment layouts and compaction that move every locator while old readers stay pinned. Unordered segments may not take the local ordinal fast path. Compare across process and architecture as the design's existing plan requires.
- Instrument offers, path/byte comparisons, path table pages read, temporary bytes, opens and query wall/CPU p95/p99 on phone-sized and 1 GB ladder. Include parallel arm with bounded workers, and the strongest simple serial arm; if same-segment loop matters, preserve it. Count no scoring work as saved by the comparator. Account for true incremental update costs separately.
- Before implementing, state the exact serialized rank/citation/coverage contract plus live uniqueness invariant; require deliberate failures when tie key, scope-before-cap or global rank assignment is broken. If no path-key comparator can reproduce existing ordering for a supported import, keep existing monolithic import path until a compatible rule is approved. If serial selection is no better in memory and is significantly slower at measured workloads, use the simplest proven per-segment merge instead. Do not change HYP-2's registered marks, phase order or format on this evidence.
- S8-T63 also corrected my previous statement on today's tie break and found rename-onto-occupied reporting and per-page unreadable scan diagnostics issues. Accept those corrections. For VQ-398 I recommend documented page-local damage increments plus existing scope-wide counters (must be unambiguous, test all pages), rather than rescanning every file at every page. Maintainer decides. S8-T51 now refuses changed digests between tuning and judging for both trials; no held-out data were read in this review.

**Handoff:** ask S8-T56's designer to verify the logical key against actual build/import order, decide whether rank selection can reuse the bounded heap, and request an independent reimplementation of the probe (including mutation tests). No runtime or format adoption. Next research: exact global/scoped score counts over live delta revisions and unchanged posting iteration, only if the new design leaves a concrete gap.
