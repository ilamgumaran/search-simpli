# Bounded writer-state updates: compare page copy and a small journal

**Proposed independent research, 30 December 2026 (Eastern).** Baseline `d51e7119d69178c9406232e73121fbedd5578c6e` (0.14.11). No feature, storage format or decision adopted. No code, native libraries, frozen cases or benchmark data changed. No engine or laptop load run.

## 1. Why this is next

The maintainer has prioritized true incremental writes before faster whole-generation rewrites. The first vision in [journey](../../../journey/01-vision.md), the expanded [vision](../../README.md) and [invariants](../../../requirements/README.md#invariants-inv) still agree: find the smallest authorized, cited evidence for a correct answer, keep retrieval separate from generation, and earn complexity by measurement. No change in that objective is proposed here.

[The incremental-indexing documentation](../../../incremental-indexing.md#what-incremental-reuses) says the documents, state and manifest are encoded whole. [Generation lifecycle](../../../generation-lifecycle.md#the-files-of-a-generation) identifies `state-N.hybstate` as writer-only, bound by the generation manifest. It also names the separate `INDEX-STATE.json` control file. The next writer, not an open query reader, uses the state section. The engine still walks and hashes eligible candidate files. These are different costs: detecting changes, persisting the state, persisting searchable evidence, and folding changes. Do not claim that reducing one reduces all four.

[S8-T55](../../../tasks/S8-T55.md) inventories state and waiting-list updates as open. [S8-T58's answer](../../reviews/2026-12-28-pull-request-40-answered.md#the-list-of-read-files) reproduces the bounded compaction work and estimates at least 3.6 MB of read-file state per publication at 100,000 files, or 72 GB for 20,000 changes (their arithmetic, not a measured format size). With that state cost included, their uniform model reduces writes by 3.2 times rather than 7.9 times when split into 64 units. The state needs its own incremental design before many searchable units. HYP-2's registered gates remain unchanged. The other agent's [research agenda](../../../../research/agenda.md) already puts bounded updates and exact evidence among the important goals. Main and the two known task branches S9-T31 and S8-T51 have not advanced since the previous 29 December review by comparison; PR #42 (relation-aware evidence) is still open. No repeat of the previous test-tool review is needed.

## 2. Existing approaches and a narrow hypothesis

This is standard storage-system territory, not a claim to invent copy-on-write or logging:

- [SQLite WAL](https://www.sqlite.org/wal.html) and its [file format](https://www.sqlite.org/fileformat2.html#the_write_ahead_log): append changed pages, commit with a marker, checkpoint to the base. Readers need a stable view and long snapshots can delay checkpoint/reuse. Use the real SQLite implementation as an external independent write/recovery baseline; do not require SQLite as a dependency of the Zig core.
- [LMDB documentation](https://lmdb.readthedocs.io/en/latest/index.html), including transactions, mapped pages and long-lived readers: persistent page-based trees are a proven option, not free of retained-space costs.
- [Twigg et al., Stratified B-trees and Versioned Dictionaries (HotStorage 2011)](https://www.usenix.org/legacy/event/hotstorage11/tech/final_files/Twigg.pdf): discusses the writes along a copied root-to-leaf path and versioned dictionary trade-offs.
- [Qiao et al., Reducing B-tree Write Amplification on Computational Storage Devices (FAST 2022)](https://www.usenix.org/system/files/fast22-qiao.pdf): page shadowing and localized logging have different amplification and read trade-offs. Their device design and numbers do not transfer to a phone.

Candidate to test: a writer-only immutable state base with one bounded log of *whole transactions*, checkpointing just touched metadata pages and their directory. Compare simpler whole-map rewrite, flat directory of changed pages, and copy-on-write (CoW) tree without a log. A commit must bind the new state root to the same searchable snapshot, exact corrections, waiting list, file identity and policy. A separate independently published latest state is not safe. A restart must never skip a missing or corrupt log fragment and mark its files as indexed.

The potentially useful contribution is the measured decision over these modes in an embedded search engine, with the same evidence semantics and resource bounds, not a new general-purpose database.

## 3. Invented byte model

This is a deliberately narrow, deterministic cost model. 100,000 **fixed slots**, 128 bytes/row (not measured), 4,096 bytes/page, 32 rows/page, 128 page references per directory page, 32 bytes/reference, a 4 KiB publication root per operation or batch. Base page-directory size is 12,906,496 bytes. The trace is 20,000 changed rows, committed singly or in batches of 16. Uniform, 90%-intended-hot subset (1,000 slots) and a consecutive-slot batch are illustrative, not measured distributions; the LCG is not a high-quality workload generator. Each arm sees exactly the same trace for a given mode/batch.

Whole rewrites all modeled row pages. Flat writes touched pages plus an entire flat reference directory. CoW copies distinct touched pages, parent pages and tree root; shared untouched pages stay. Journal writes immutable fragments (64-byte header plus rows, rounded up to pages), plus one publication root per transaction. Checkpoint copies distinct dirty pages, parents, tree root and publication root, then empties the live journal. Charge the final drain, even though it falls after the final edit. Bounds: 2,048 rows, 2 MiB allocated log fragments and either 64 or 512 fragments; flush before exceeding any bound. No actual compression, fsyncs, filesystem allocation, recovery read time or memory measured. The current model cap is on a live journal only; old pinned roots may retain older logs. The model charges a separate 4 KiB root on every publish; actual section/manifest formats are not this layout. The directory ref size is an assumption, and slots leave no header room on leaf pages; use real encodings and occupancy next. The model cannot support arbitrary insertions, data-dependent page splits, arbitrarily long paths/labels or rename allocation.

Measured by executing the code below in an isolated JavaScript runtime. Decimal MB. Peak fold is bytes of one checkpoint, not whole memory or disk. Each cap is a separate arm.

| Trace | Batch | Fragment cap | Whole MB | Flat MB | CoW MB | Journal incl. fold MB | Peak fold MB | Folds | Peak fragments | Peak log MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 1 | 64 | 256081.920 | 2211.840 | 327.680 | 276.840 | 0.373 | 313 | 64 | 0.262 |
| uniform | 1 | 512 | 256081.920 | 2211.840 | 327.680 | 243.630 | 2.085 | 40 | 512 | 2.097 |
| uniform | 16 | 64 | 16005.120 | 214.860 | 153.104 | 82.862 | 3.768 | 20 | 64 | 0.262 |
| uniform | 16 | 512 | 16005.120 | 214.860 | 153.104 | 71.983 | 6.349 | 10 | 128 | 0.524 |
| hot | 1 | 64 | 256081.920 | 2211.840 | 327.680 | 216.461 | 0.217 | 313 | 64 | 0.262 |
| hot | 1 | 512 | 256081.920 | 2211.840 | 327.680 | 180.650 | 0.487 | 40 | 512 | 2.097 |
| hot | 16 | 64 | 16005.120 | 200.622 | 90.178 | 22.974 | 0.745 | 20 | 64 | 0.262 |
| hot | 16 | 512 | 16005.120 | 200.622 | 90.178 | 20.451 | 1.122 | 10 | 128 | 0.524 |
| cluster | 1 | 64 | 256081.920 | 2211.840 | 327.680 | 277.115 | 0.373 | 313 | 64 | 0.262 |
| cluster | 1 | 512 | 256081.920 | 2211.840 | 327.680 | 243.991 | 2.109 | 40 | 512 | 2.097 |
| cluster | 16 | 64 | 16005.120 | 140.636 | 22.909 | 19.640 | 0.492 | 20 | 64 | 0.262 |
| cluster | 16 | 512 | 16005.120 | 140.636 | 22.909 | 18.633 | 0.877 | 10 | 128 | 0.524 |

**Interpretation:** under uniform single-row changes, CoW costs 327.680 MB modeled writes; bounded journal costs 276.840 MB with 64 fragments or 243.630 MB with 512. In the clustered batch-16 trace, plain CoW costs 22.909 MB and the 64-fragment journal 19.640 MB: modest savings for extra replay and recovery machinery. In the hot batch-16 trace the journal with 64 fragments costs 22.974 MB against CoW 90.178 MB, much more promising. The larger fragment cap trades lower total writes for longer recovery chains and larger checkpoints. The batch itself changes the result markedly. For small, clustered transactions, prefer plain page copy unless a real measurement shows the journal pays for itself. The almost three orders of magnitude advantage over whole-map rewriting is against an intentionally crude fixed-slot baseline, not the current engine's measured bytes or a claim about search speed. Even a small journal may produce many separate files, temporary entries, directory syncs, and write amplification; compare a single bounded append file with committed prefix semantics as well as distinct immutable fragments. Never allow a manifest to grow linearly with every historical edit, or a chain to grow without byte and fragment caps. Both require real retention/cleanup caps.

```js
// Run with node (no libraries). Invented fixed-slot state, not engine bytes.
const N=100000,P=4096,R=128,F=128,L=Math.floor(P/R),ops=20000;
function trace(mode,batch) {
 let s=193421; function next(){s=(Math.imul(s,1664525)+1013904223)>>>0;return s;}
 let a=[]; for(let i=0;i<ops;i+=batch){
   let tx=[]; let start=next()%N;
   for(let j=0;j<Math.min(batch,ops-i);j++){
     let hot=next()%10<9, x=next()%N;
     tx.push(mode==="hot"&&hot?x%1000:mode==="cluster"?(start+j)%N:x);
   }a.push(tx);
 }return a;
}
function model(mode,batch,cap,maxFragments){
 const tr=trace(mode,batch), leafCount=Math.ceil(N/L), parentCount=Math.ceil(leafCount/F);
 const body=leafCount*P, dir=(parentCount+1)*P, flat=Math.ceil(leafCount*32/P)*P;
 const pages=keys=>new Set(keys.map(k=>Math.floor(k/L)));
 const cow=p=>P*(p.size+new Set([...p].map(k=>Math.floor(k/F))).size+1);
 let total={whole:0,flat:0,cow:0,journal:0,checkpoint:0,checkpoints:0,peakFold:0,peakLog:0,peakFragments:0,peakLogBytes:0};let dirty=new Set(),rows=0,fragments=0,logBytes=0;
 function flush(){if(!rows)return;let b=cow(dirty)+P;total.checkpoint+=b;total.peakFold=Math.max(total.peakFold,b);total.checkpoints++;dirty.clear();rows=0;fragments=0;logBytes=0;}
 for(const tx of tr){
   const p=pages(tx);total.whole+=body+P;total.flat+=p.size*P+flat+P;total.cow+=cow(p)+P;
   const frag=Math.ceil((tx.length*R+64)/P)*P; if(rows+tx.length>cap||fragments+1>maxFragments||logBytes+frag>2*1024*1024)flush();
   // A transaction is one immutable log fragment rounded to a page + a separate root.
   total.journal+=frag+P;fragments++;logBytes+=frag;total.peakFragments=Math.max(total.peakFragments,fragments);total.peakLogBytes=Math.max(total.peakLogBytes,logBytes);
   rows+=tx.length;for(const k of p)dirty.add(k);total.peakLog=Math.max(total.peakLog,rows);
 }flush();
 return {mode,batch,cap,whole:total.whole,flat:total.flat,cow:total.cow,wal:total.journal+total.checkpoint,folds:total.checkpoints,peakFold:total.peakFold,peakRows:total.peakLog,peakFragments:total.peakFragments,peakLogBytes:total.peakLogBytes,base:body+dir,maxFragments};
}
for(const mode of ["uniform","hot","cluster"])for(const batch of [1,16])for(const maxFragments of [64,512])console.log(JSON.stringify(model(mode,batch,2048,maxFragments)));
```

## 4. Logical replay probe

A second, smaller model turns the log into actual toy map updates, with tombstones, upserts and replace-destination renames when the source exists. A transaction is atomic; a rename is two rows in one transaction. This does not choose the engine's rename or collision policy. Replay checks exact parent and successor epochs. A separate direct-map oracle checks before and after publication, after checkpoint, and against pinned historical roots. Missing fragments deliberately refuse. No filesystem calls, checksums, concurrency, actual path keys or search ranking are modeled. In particular an epoch-valid corrupt payload is not detected by this toy; production needs content integrity and binding to the searchable generation.

Run result: 1,000 transactions (244 renames, 318 deletes, 438 upserts), 15 checkpoints, 5,510 current/historical map checks, 2,000 abstract root-publication checks, 1,000 missing-fragment refusals, 10 pinned snapshots. All equality and refusal checks passed. Counts are comparisons, not unique fault-injection trials on disk.

```js
// Small logical replay check; not a filesystem crash test.
const N=512, transactions=1000, cap=64;
let rng=917;function next(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng;}
function same(a,b){return a.size===b.size&&[...a].every(([k,v])=>b.get(k)===v);}
function apply(m,rows){for(const [k,v] of rows)if(v===null)m.delete(k);else m.set(k,v);return m;}
function replay(s){let m=new Map(s.base);let prev=s.baseEpoch;for(const t of s.chain){if(t.prev!==prev||t.epoch!==prev+1)throw Error("broken chain");apply(m,t.rows);prev=t.epoch;}if(prev!==s.epoch)throw Error("wrong head");return m;}
let oracle=new Map(Array.from({length:N},(_,k)=>[k,"initial:"+k]));
let state={base:new Map(oracle),baseEpoch:0,chain:[],epoch:0};
let pinned=[], checks=0,crashChecks=0,missingRefusals=0,checkpoints=0,renames=0,deletes=0,upserts=0;
for(let i=1;i<=transactions;i++){
 let key=next()%N,kind=(next()>>>16)%3,rows;
 if(kind===0){rows=[[key,null]];deletes++;}
 else if(kind===1){let dest=(key+1+((next()>>>16)%(N-1)))%N; let v=oracle.get(key);
   if(v===undefined){rows=[[key,"new:"+i]];upserts++;}
   else {rows=[[key,null],[dest,v]];renames++;}
 }else{rows=[[key,"new:"+i]];upserts++;}
 let old=state,oldExpected=new Map(oracle);
 let appended={...state,epoch:i,chain:[...state.chain,{prev:state.epoch,epoch:i,rows}]};
 // Before atomic head replacement: previous root is visible. After: complete new root.
 if(!same(replay(old),oldExpected))throw Error("prepublish mismatch");crashChecks++;
 apply(oracle,rows);
 if(!same(replay(appended),oracle))throw Error("postpublish mismatch");crashChecks++;
 // If an interior or end fragment disappears, replay must refuse, never silently skip.
 let broken={...appended,chain:appended.chain.filter((_,j)=>j!==Math.floor(appended.chain.length/2))};
 try {replay(broken);throw Error("accepted incomplete");}catch(e){if(e.message==="accepted incomplete")throw e;missingRefusals++;}
 state=appended;
 if(state.chain.length===cap){state={base:replay(state),baseEpoch:i,chain:[],epoch:i};checkpoints++;}
 if(!same(replay(state),oracle))throw Error("replay mismatch");checks++;
 if(i%100===0)pinned.push([state,new Map(oracle)]);
 for(const [s,m] of pinned){if(!same(replay(s),m))throw Error("pinned mismatch");checks++;}
}
console.log({transactions,renames,deletes,upserts,checkpoints,checks,crashChecks,missingRefusals,pinned:pinned.length});
```

Counterexample to a separate state publication: searchable snapshot G contains old text and old rights; a writer persists the state for G+1, then dies before publishing postings. On restart, if the writer trusts the new hash/labels in independently published state as evidence that the file is already indexed, it may skip rebuilding it. An old passage may remain visible under stale rights or changed data; the map can be internally correct while the answer is wrong. The reverse publication order may also hide a deletion or redo work. The root must identify one complete snapshot with state and postings/corrections, never independently choose their highest epochs. This is a logical counterexample, not an observed fault in the shipped engine.

## 5. Request to the implementing agent for Thursday's incremental design

1. Measure **actual** writer state, waiting-list records, documents, postings, profile, source and manifest bytes in the 100 MB and 1 GB existing runs. Separate writer-state bytes from files read/hashed and filesystem allocated bytes. Include no-op, single edit, rename, delete, re-add, import, changed rights, unreadable and partially processed directories. Specify exact canonical keys, stable IDs, variable-length and oversized record behavior, key collision, duplicate/normalization policy. File-state change alone must not authorize a passage or broaden access.
2. Keep HYP-2's current one-base/one-delta registration intact. Model a whole state base, sorted bounded journal (and full checkpoint as the simpler first baseline), fixed pages or a small CoW tree, dirty-page bounded checkpoint if justified. Compare actual row sizes, a plain SQLite transactional table under matched durability (WAL with checkpoint included), and existing writer. Include checksums, real sync/rename costs, per-batch root, all recovery state and allocation. No mandatory third-party runtime dependency. A local metadata dictionary must not force query readers to load it.
3. Draw a single commit record. Define precisely which bytes are immutable, when new files and directories are synced, when the manifest becomes reachable, and acknowledgment only after durable publication. A fragment chain has complete verified digest/epoch/length/parent links and maximum bytes and fragments; reject mixed versions, missing links, truncation, duplicate or reordered transactions, unsupported fields and mismatched state/posting epochs. Reopen old valid complete snapshot only as explicitly allowed by the freshness contract; never report the failed new one as indexed. Old readers, sync folders, stale leases, concurrent writers, and secure erase need independent tests. File retention follows reachability from live and retained/pinned roots, not just latest manifest; deletion acknowledgment beyond logical invisibility must wait for authorized erasure requirements. Cap scratch plus retained bytes and define behavior when folding cannot finish, before any irreversible format change.
4. Test against a fresh full rebuild and an independent map oracle after every change in an invented small sequence; compare exact global/scoped rankings, payload and citations (including filename, title, fuzzy forms, source retention off), status and waiting counts. Inject crashes before/after every durable write and publication boundary; missing/corrupt and mixed state/postings must fail closed. Test a no-op emits no new generation, atomic same-transaction delete/re-add, rename to occupied path, permission grant/revoke under old handles, 1,000 random operations plus independently authored edge cases. Measure p95 random lookups, full scan/recovery, oldest pinned generation and cleanup, write cost per successful edit, false skips in detection, startup memory, and p95 search latency under concurrent writes. Include final drain, high-water marks, actual fsyncs, and offered request outcomes. Do not treat a bounded metadata journal as a bound on full-text rehashing.
5. **Proposed gate for a new, separately registered metadata trial** (not altering HYP-2): exact map, ranks, citations, rights and coverage or stop on first violation; zero acknowledged changes lost through the tested crashes, no unbounded log or retained disk, no silent scope widening. Predeclare workload, caps on the target device, acceptable recovery and writer-state scan time and total end-to-end write and query cost. Measure a simple page-copy arm first. Add the journal only if it saves at least 20% of total writer-state bytes including folds/retention over that arm on a representative small-edit trace, without increasing p95 recovery beyond a predeclared device cap or worsening search quality/phone footprint. This 20% is a proposed complexity hurdle, not an observed target or adopted gate. Report regressions separately for hot, uniform, churn and burst traces, not only averages. Stop if the simple base+delta plus simpler state layout meets the actual device budget.

**Next research:** the metadata solution and bounded construction should be settled before scaling the 100 GB proof. For retrieval, retain the relation-aware evidence work in PR #42 as a separate candidate, and independently repair/audit the two-fact and frozen-set tools before counting evidence quality. Neither storage work nor lower latency substitutes for correct grounded answers.

**What I did not do:** no Zig build, engine benchmark, real filesystem crash test, real state-page layout or held-out judging. Read main project's state, two vision pages, requirements invariants, research agenda/register, HYP-2 and current incremental/lifecycle docs in part, S8-T55/S8-T58 and the PR #40 answer in part. Read current Git metadata rather than reopening unchanged task reports. Found prior work through primary documentation/papers; the byte and replay tests use wholly invented rows. Request independent reproduction and a design response, not implementation approval.
