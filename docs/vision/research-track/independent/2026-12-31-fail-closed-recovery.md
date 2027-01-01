# Recover a complete index, not a plausible one

31 December 2026. Proposed independent research; no decision or engine change. Main read: `647a4416ce36a5a227c416081f71fb3e08b17880`. Branch reports read: [S6-T95](https://github.com/ilamgumaran/search-simpli/blob/a63f471086fb60389723074da361d808244da7d6/docs/tasks/S6-T95.md), [S8-T79](https://github.com/ilamgumaran/search-simpli/blob/d1c299b4d53417a862b46e26ac922ce699814eb7/docs/tasks/S8-T79.md), [S8-T65](https://github.com/ilamgumaran/search-simpli/blob/5a4e2e514e4625487ea0b7406332f46614cdb10c/docs/tasks/S8-T65.md). Related [PR 45](https://github.com/ilamgumaran/search-simpli/pull/45), [publication recovery](../../../publication-recovery.md), [generation lifecycle](../../../generation-lifecycle.md), F-59, F-86, F-106–108. No engine built or held-out cases read here.

## Finding and priority

S8-T65's test-only proof is a useful next step: 19,200 synthetic content comparisons, plus the tester's additional cases, equal; the tester also independently checked 2,748 live postings including positions. It is not the entire query contract (no vectors, default fuzzy/fold, prefixes, collapse or time). Continue its oracle; do not approve disk format on this result.

**High: HYP-2 and incremental publication must distinguish a complete authoritative input from a partial update.** S6-T95's builder reports an actual host-fed apply over an index with a missing section: 13 documents become one, exit zero, `recovered: missing_section`. That is reported by the builder, not rerun here. On main, `zig/src/core/apply.zig:955–967` catches FileNotFound, AccessDenied and InputOutput from opening the previous generation, releases the previous mapping and continues with no previous generation. At 898–900 the optional expected-generation check compares the manifest number, not the successful verification of its contents. A matching expected number is thus not proof that all old files were loaded. At 1507–1523 the manifest is published before the state pointer is saved; failure in the latter can report failure after publication. S8-T79 also independently identified this ambiguity and shared-file cleanup risk.

The local folder can be reconstructed if a full authoritative, scoped inventory and its bytes are actually available. A host's one-file change is not that inventory. Declaring a root, having a file checksum, or finding an older complete generation is not authority to drop the missing records or restore revoked ones. A synced folder with unavailable files is not necessarily a complete inventory either. See the [founding vision](../../../journey/01-vision.md): authorized evidence and explicit coverage are non-negotiable.

## Small proof and counterexample (model)

There are two untouched file keys besides the new file in the batch. Each can be absent (0), visible (1), or present but hidden from this asker (2). Assume an older valid snapshot, a broken current snapshot with no readable truth for those keys, and a batch that adds the third file. Give the recovery algorithm the older snapshot and identical batch. Two different committed histories can reach the same observations: for instance, the second file was retained or its rights were revoked. No algorithm can get both current answers right without more trusted evidence. An older snapshot can be *valid* but unsafe to serve as current. This is an information limit, not a novel journaling algorithm.

The following exhaustive script was run in JS. The two older and two newer states vary independently. An exact state comparison includes hidden records; an unauthorized result includes deleted or hidden records offered to the asker. Missing-visible and unauthorized counts can overlap.

```js
const states = [0,1,2].flatMap(b => [0,1,2].map(c => [b,c]));
function check(got, now, out) {
  out.n++;
  out.wrong += Number(got.some((x,i)=>x!==now[i]));
  out.unauthorized += Number(got.some((x,i)=>x===1 && now[i]!==1));
  out.missing += Number(now.some((x,i)=>x===1 && got[i]!==1));
}
const blank=()=>({n:0,wrong:0,unauthorized:0,missing:0});
let batch=blank(), fallback=blank(), verified=blank(), gaps=blank();
let rejected=0;
for (const old of states) for (const now of states) {
  check([0,0],now,batch);
  check(old,now,fallback);
  for(let mask=0;mask<4;mask++){
    // Two authoritative log records (including no-ops).
    const got=old.map((v,i)=>mask>>i&1?now[i]:v);
    if(mask===3) check(got,now,verified);
    else { rejected++; check(got,now,gaps); }
  }
}
console.log({batch,fallback,verified,gaps,rejected});
```

| Rule (model, not engine results) | Cases | Wrong state | Unauthorized | Missing visible |
| --- | ---: | ---: | ---: | ---: |
| Batch only | 81 | 72 | 0 | 45 |
| Restore older plus batch | 81 | 72 | 32 | 32 |
| Complete verified replay | 81 | 0 | 0 | 0 |
| Replay with missing record(s), unchecked | 243 | 180 | 68 | 68 |

A verified high-water sequence would refuse all 243 incomplete log cases, even those where the missing records happened to be no-ops. The 81 complete replays are exact by construction. These are exhaustive *toy configurations*, not frequencies in real corpora; actual failure rates, byte costs, replication, generation IDs, erasure and source changes are not measured. The new batch's third file is constant in all arms. Neither old generation fallback nor partial replay is proposed as current recovery.

## Proposed smallest repair and later option

1. **Before sharing any sections, fail closed on a broken existing generation for ordinary host-fed delta updates.** Keep the last manifest and files untouched. Do not silently convert missing, denied or I/O-error sections into an empty index. First creation in a confirmed empty directory is different. Evidence of an earlier generation but no manifest is a recovery state, not first creation. Return a documented recovery-required refusal, with no content or private path in the error. Make full authoritative rebuild a distinct explicit operation. Do not infer completeness from the set of named roots. If the source is a directory walk, preserve the declared inventory/scope semantics and report unavailable input rather than certify an incomplete inventory.
2. **Distinguish publish outcome from secondary pointer maintenance.** The existing bound state section is authoritative after publication. A state-pointer failure after a known durable commit must not look like a refusal to apply; return generation and a maintenance warning. If manifest replacement durability is uncertain, report an indeterminate outcome, reconcile under the writer lease before a retry, and retain both eligible roots. Use the existing expected-generation check to prevent blind retries. A request identity/receipt is optional if an application needs exact acknowledgement across a lost response; a generation number alone cannot identify its own batch after other writers publish. Do not mislabel uncertainty as success.
3. **No automatic fallback to an older generation as current.** An administrator may separately inspect/restore a verified backup, but serving it requires current authorization and explicit stale/rollback status or a verified replay to the acknowledged high-water mark. Do not reintroduce erased or revoked content. Keep old roots as recovery material according to retention and erasure policy, not as a source of current rights.
4. **Optional host recovery journal, only when needed.** A reproducible base manifest digest, exact ordered changes (including deletions, labels, renames and waiting state), durable commit identity/high-water mark and checksummed records can prove replay completeness. It may contain private content; use host-owned protected storage and retention/erasure policy. A checksum alone does not establish authority or prove no missing tail. If complete replay is impossible, refuse or request an authoritative re-ingest. Do not require a database or journal on a phone that can simply rebuild. Do not introduce a second write-ahead log before measuring need.

Prior art: [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html) uses a recovery journal and ordered durable writes; [SQLite WAL](https://www.sqlite.org/wal.html) separates log commit from checkpoint and preserves reader snapshots; [PostgreSQL continuous archiving](https://www.postgresql.org/docs/18/continuous-archiving.html) requires a complete WAL sequence from a suitable base and distinguishes recovery timelines. These are established recovery principles, not claims that the engine needs either database. A commit receipt, authoritative source contract and replay sufficiency are the useful seams here.

## Next task and gates

Request a narrowly scoped separate recovery task before Step 2 of the incremental format. The maintainer decides behavior and any public error/contract version. First reproduce S6-T95 and the post-publish failure via fault injection, not actual power cuts. Test missing/denied/IO-error manifest or mandatory section; absent manifest with old traces; complete authoritative re-ingest vs named-file delta; previous backup with revoked label or deleted file; replay gap/duplicate/other timeline; disk full before/after manifest rename and after known durable sync; retry at old/new expected generation and intervening writer. Include directory enumeration failure, and a file changing between inventory and reading. Test imports/no retained source and shared base references. Check every door that can write, read back all live evidence and rights against a fresh independent state oracle, and compare return outcome against the manifest's actual state. Zero successful partial replacement, zero unauthorized stale results, zero deletion of reachable sections, zero ambiguity misreported as committed/refused. Named uncertainty is acceptable only when reconciled before any new mutation. Measure real extra bytes, time and retained disk by workload beside today's engine. Process kills and synthetic persistence states do not prove the real storage power-loss barrier; state the tested durability mode.

No production format approval. Prioritize this small safety fix and S8-T65 correctness proof ahead of the memory-bounded builder and 10 GB run; continue alternate-term research in parallel without changing the default ranking.

## Two additional fault sites, verified on main at `72cc9101c0b5074574afe8d2c4f96a3115af97f7`

Source findings only; no engine was run.

- **Committed write, report allocation failure.** [`apply.zig:1527–1534`](https://github.com/ilamgumaran/search-simpli/blob/72cc9101c0b5074574afe8d2c4f96a3115af97f7/zig/src/core/apply.zig#L1527-L1534) makes six fallible `toOwnedSlice` calls after publication and the secondary pointer save. Fixing the pointer alone cannot close the commit-result ambiguity. Plant a deterministic allocator failure with a nonempty list requiring an allocation; verify the durable manifest, exact live records and returned status. Finalize fallible report buffers before publication or return a minimal known-committed result without further allocation. Response serialization or transport failure may still be indeterminate to the caller.
- **Unknown roots are not unbound files.** [`lifecycle.zig:410–446`](https://github.com/ilamgumaran/search-simpli/blob/72cc9101c0b5074574afe8d2c4f96a3115af97f7/zig/src/core/lifecycle.zig#L410-L446) aborts on manifest read/decode failure but treats every manifest stat error as zero bound names. [`acquireWriterReporting`](https://github.com/ilamgumaran/search-simpli/blob/72cc9101c0b5074574afe8d2c4f96a3115af97f7/zig/src/core/lifecycle.zig#L457-L462) sweeps before previous-generation validation. A manifest may bind a valid temp-shaped filename. Inject AccessDenied or I/O error into manifest lookup with such a section present. Require that the sweep deletes nothing until bindings are established. Distinguish positively absent from unknown. Check every reachable filename and its content. This is another F-106-style gate, not a format change.
