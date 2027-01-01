# Review of S8-T56: safe admission and byte-aware folds

Status: independent review/proposed research, 31 December 2026. Read baseline `45636547556b5a51020e734930e2b51a5631bc0e` (S8-T56 merged). Reviewed its design, task/test/mends, cost-model source and VQ-399–403. No engine run, native package change, held-out case or approval of a storage format.

## Verdict

Proceed with **step 1, the two-part in-memory query correctness and timing prototype**. Do not approve a one-way format or a 10/100 GB run on the strength of the arithmetic. The design incorporates the prior reviews: all seven sections, segment-local references, whole-file tombstones, one-live-file version checks V1–V8, distinct ranking orders, globally scoped counts, and separate operation-level oracle. The 13.8 MB two-part mean at 1 GB is a model, not a measured update. The following are remaining decisions/gaps, in priority order.

### 1. High: a hard limit must prevent a forced fold from overrunning the device

Place: incremental-updates.md, I5/I7, "The fold, and what bounds it", VQ-401, and step 7. The design says that on reaching twice the file-count threshold the update must perform a whole fold itself. But it also says no fixed fold memory limit exists. A host that never calls fold is a problem; a forced fold beyond available RAM/disk is worse. It cannot be saved by a low amortized write number. At the 1 GB ladder, the old generation is 1.871 GB, the fold writes 2.356 GB including scratch. These are distinct from peak on-disk occupancy.

Conditional planning arithmetic for PR 39's 100 GB goal, assuming unchanged index ratio, same sized old/new bases and no physical sharing/compression: 100 GB corpus + 2 × 187.13 GB index = **474.26 GB** simultaneously, even before scratch, delta, retained generations, model files and reserve. The previously reported laptop capacity was about 393 GB available, not a new measurement. If all modeled scratch (~48.46 GB) overlapped those allocations, it would be about 522.72 GB, not a measured peak. A whole-base replacement under those assumptions is infeasible even without a reserve. This is not a forecast of actual 100 GB stage sizes.

Recommendation: distinguish soft fold target, hard admission/resource limit, and a recoverable capacity refusal. Before accepting a write/fold, reserve projected new sections, scratch, pinned old generations, rollback, filesystem overhead and free-space safety margin; cap memory before starting. If the fold cannot fit, keep the last valid manifest and return a precise, retryable result (not an unbounded forced fold or silently lost change). Permit host scheduling when safe; no silent relaxation of search or rights. Record pending fold debt, actual peak temporary bytes and allocated, not just logical, bytes. A whole fold that cannot fit on the declared target device is enough reason to advance bounded compaction units before 100 GB even if the average writes look good. No blanket approval for the proposed 8-part layout.

### 2. High: fold policy needs bytes and repeated/uneven updates, not just file count

Place: VQ-401, I3/I4/I8, model assumptions and `update_cost_model.py::levels/fold_updates`. The square-root threshold counts files of one average size. This is explicitly acknowledged, but the hard limit and stop rules must not mistake that count for a bound on cost. A small set of large changing text files can dominate rewrites even at a constant total corpus size.

A bounded invented-data probe below isolates this issue. 73,773 files, aggregate effective small-part write cost per file derived from S8-T56's 1 GB section sizes, lexical inflation 1.5 and scratch factor 0.7234 (rounded as on the page). Base fold cost fixed at 2,355.9 MB. 1% of files have 50 times the mean cost, remaining sizes chosen so the total is unchanged. 10,000 edits per workload; a repeat replaces the same cost, not another record. Uniform, 90%-hot draws from the large group (remaining draws uniform), and one repeatedly edited large file. Each update rewrites all distinct changed-file bytes accumulated since the last fold. Charge the final owed fold too. Compare file threshold 384 with byte targets that are multiples of 384 times mean effective write cost (15.27 MB). This is not peak disk, actual lexicon compression, I/O, elapsed time, or an empirical optimizer. No delete/growth/relabel, queries or parallelism.

| Workload | Policy | Mean written MB incl folds | Largest ordinary delta rewrite MB | Folds incl final |
| --- | --- | ---: | ---: | ---: |
| Uniform | file count | 13.88 | 21.49 | 26 |
| Uniform | byte target 1× | 13.89 | 17.18 | 26 |
| Uniform | byte target 8× | 60.82 | 124.12 | 4 |
| Large-hot | file count | 370.33 | 686.64 | 21 |
| Large-hot | byte target 1× | 273.34 | 16.02 | 1,123 |
| Large-hot | byte target 4× | 99.11 | 61.81 | 286 |
| Large-hot | byte target 8× | 96.16 | 123.56 | 139 |
| Large-hot | byte target 16× | 142.16 | 245.05 | 67 |
| Same large file | all tested targets | 2.22 | 1.99 | 1 |

The fixed small byte target caps the ordinary rewrite much more tightly but causes hundreds of full folds. The wide target is bad on the uniform workload; merely switching units does not solve it. The same-large case proves why a cumulative changed-byte counter must distinguish live delta size from repeated edits. No universal target is selected from this toy. At most one edited file's cost overshoots a threshold in this simulation; real admission must predict bytes of the *next* batch before it writes or refuse capacity. The base is held constant; additions and removals need their own long-run scenarios.

Candidate later trial: fixed count, actual measured live delta bytes, and a simple bounded soft-target policy using measured new-distinct delta bytes per update and measured fold cost. The ideal square-root threshold of a linear model follows balancing average delta rewrite with amortized fold, but neither rate nor peak disk is fixed in practice. Use an independently imposed hard byte/memory/debt cap; choose a soft target below it. If the required target fails the real quality/latency/resource gate, compare a middle tier or bounded units rather than letting write stalls become indefinite. Log complete workloads including refused/queued updates, fold debt and end-of-run drain. Freeze gates before actual tests; leave HYP-2 unchanged. [RocksDB Write Stalls](https://github.com/facebook/rocksdb/wiki/Write-Stalls) provides prior art for soft and hard compaction-debt backpressure. [Lucene IndexWriter 10.5.2](https://lucene.apache.org/core/10_5_2/core/org/apache/lucene/index/IndexWriter.html) documents temporary merge space and readers retaining old files. Not a claim of new invention.

Reproduce with JS (V8; no downloads or repo data):
```js
let seed=193421;
function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0}
const N=73773,base=2355900000,
avg=(1871305433+0.5*669928759+0.7234*1.5*669928759)/N,
cap=Math.floor(Math.sqrt(2*N)),budget=cap*avg,L=Math.floor(N/100),
large=50*avg,small=(N*avg-L*large)/(N-L),res=[];
for(const workload of ["uniform","large-hot","same-large"]){
 const ops=[];
 for(let i=0;i<10000;i++){
  let u=rnd();
  let f=workload==="same-large"?0:
    workload==="large-hot"&&u%10<9?rnd()%L:rnd()%N;
  ops.push(f);
 }
 for(const m of [0,1,2,4,8,16,32]){
  let live=new Set(),size=0,w=0,folds=0,peak=0;
  for(const f of ops){
   if(!live.has(f)){live.add(f);size+=f<L?large:small}
   peak=Math.max(peak,size);w+=size;
   if(m===0?live.size>=cap:size>=budget*m){
    w+=base;folds++;live.clear();size=0;
   }
  }
  if(live.size){w+=base;folds++}
  res.push({workload,m,folds,meanMB:+(w/ops.length/1e6).toFixed(2),
    peakMB:+(peak/1e6).toFixed(2)});
 }
}
console.log(JSON.stringify(res));
```

### 3. High: distinguish immutable publication from verified bytes after open

Place: "Safety", VQ-402 and step 5. VQ-402(b) says a damaged base is found at the next full open and no answer is ever given from it; step 5 proposes reusing already checked mapped sections. Neither a name/length/header check nor earlier checksum proves the bytes are unchanged after validation. Concrete scenario: a synced/external process or media damage changes a payload byte in place without changing length, after first open/verification. The next update may publish a reference to it; a handle reusing the mapping is not a new full check. This is a trust-boundary counterexample, not observed Zig corruption.

Recommendation: VQ-402(c) is preferable, full verification on explicit request and fold/fresh open, fast update only for trusted immutable storage and report verification scope. Pin exact descriptor/identity and checksum in each handle; never trust path or mtime alone for reused data. Define what happens when an external change is discovered, and the guarantees for open readers and copied/synced roots. If a stronger post-open corruption guarantee is needed, use verified-block reads or an immutable private copy and measure the cost. Add planted same-length payload damage, replaced inode, truncated reused part, stale manifest and power-loss tests for both fresh and reused opens; don't claim it is impossible for a corrupt byte to reach a reader absent such a mechanism. VQ-342/erasure and retention remain separate open decisions.

### 4. High before a writer: check postings, exact counts and rights against an independent oracle

Place: V7 paragraph explicitly says no publication check compares lists to passages; `terms/postings` reports open, scope shortcuts and root-label overlay proposed. A carried part can have correct path/hash, passage IDs and labels but a missing word occurrence or positional posting, so V1–V8 may all pass while query results differ. An example: remove a posting for a rare word from a carried passage, retaining the passage and its state. A separate reader that only lists live files/IDs misses it too. The existing all-query oracle must exercise word membership and positions; a finite query sample does not prove all postings.

Recommendation: first verify new/rewritten unit's decoded term->(live locator, frequency, positions) against independent analyzer/positional oracle, plus title/name lists, aggregate length and per-label counts. Plant a dropped/extra posting, wrong position/term frequency, one stale word from a dead version, root relabel with old and new readers and last visible witness; compare exact counts & score bits against rebuild. Count this readback/verification and memory in actual update measurements, not free. For exact `terms/postings` status and update reports, compare scoped live lazy counting vs forward term incidences or exact corrections only if measured cost requires; do not silently change a report's semantics or force corpus-wide scans on ordinary updates. Rights revocation at pinned snapshot boundaries must be explicitly distinguished from erasure; test that no new scope sees revoked data, and define what a previously authorized pinned reader may still access. No adoption of a new side index.

### 5. Medium: define move semantics for kind changes and unretained source

Place: VQ-403, exceptions, "The fold". Today's move preserves the old cutter and may return different scores/headings from a fresh build (S8-T56 cites a measured .md-to-.txt case). Prefer same-cutter cheap move; recut from exact retained source for a changed cutter/type where supported, but when the exact source is unavailable, refuse with a specific need-for-content reason or explicitly preserve legacy behavior until the maintainer chooses. Never silently claim fresh-build equivalence. Test supported-to-excluded extension, reverse direction, occupied destination, retained/nonretained and renamed file where imported vector or metadata cannot be regenerated. Set exact answer/metadata/coverage contract before making that one-way change. Forward compatibility with older clients/writers stays explicit.

## Recommended sequence and maintainer questions

- VQ-399: simple two parts first as a prototype, not as an unconditional production architecture; format capable of more is only a proposal. Step 1: full correctness by query mode, disjoint live file ownership, exact score, rare/fuzzy/fold near terms, title/name/coverage, cold/warm CPU and memory. No file-format change. Run HYP-2 with its own predeclared gates.
- VQ-400: one deliberate one-way format decision only after the prototype, backup/restore and migration tests; moving waiting/skipped lists and root labels changes privacy and retention behavior, so do not bundle without validating them.
- VQ-401: host-scheduled fold with hard capacity admission, measurable debt, explicit no-commit refusal under pressure. A forced fold is conditional on successful resource reservation, not guaranteed at a file count.
- VQ-402: opt-in full verification plus well-specified fast trusted-immutable path.
- VQ-403: recut when exact source available; explicit compatibility/refusal for unavailable source, not a hidden difference.
- Next gate: 100 MB and 1 GB actual incremental prototype, then 10 GB only after measured CPU/memory/disk/latency/answer/citation gates. Bounded initial build and bounded rollover/compaction may be required before 100 GB. No benchmark, gate relaxation, irreversible storage change or runtime implementation is authorized by this page.

Ask the implementation agent to independently repeat the size-skew probe, include variable-size/deletion/append/churn workloads in the measured model, and make recommendations for safe admission with old readers; compare the strongest simple policy with more complex options only where it fails.
