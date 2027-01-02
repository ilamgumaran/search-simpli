# A folder walk is not an authority for access rights

1 January 2027. Independent research, proposed; read main at `f7538cedea428a089c499daa6c09359fe4a2eadd`. No engine, format, contract, package or decision change.

## Why now

[S8-T85](../../../tasks/S8-T85.md) independently confirmed a serious issue: a label on an unchanged file is erased by an ordinary folder update. It also measured the loss of four files in two host roots (17 → 14, despite adding one folder file) during recovery; a later folder walk cannot restore them. I agree with the author's priority: VQ-465 first, then VQ-405/464, then 406/407. I recommend VQ-465(b) for existing paths, with the following qualification. The remedy described there is necessary but not sufficient if labels protect the logical document rather than just its path.

**New counterexample, from source plus a model, not a new engine run.** A folder's walk sends no file labels (`zig/src/core/indexer.zig:416–420`), disables rename detection (438–440), and marks a complete legacy root. `apply.zig:1320–1368` takes labels from the change for carried and fresh content; 1373 onward removes unseen keys. The documented folder rename is remove + add (`docs/incremental-indexing.md`, Roots, host-fed changes and INDEX-STATE v2). Even retaining labels on existing keys does not protect a restricted file renamed from one path to another. After a delete and subsequent reappearance the old record is gone as well. Neither the hash nor the path alone demonstrates that access was granted.

A path policy and an object policy are different: if the maintainer chooses a named path restriction, its inheritance and deletion lifecycle must be stated, and movable confidential objects must not rely on it. If the policy follows the object, an untrusted walk cannot infer it. Host-supplied explicit moves already have defined label preservation; a walk does not receive those identities. The source and docs above do not establish real filesystem ACL synchronization. This is about Simpli's required_labels, not OS permissions.

## A small impossibility proof and bounded experiment

Let old paths a and b contain identical bytes; a requires staff, b is public. Both old paths disappear and new paths c and d contain those bytes. Consider two histories: a→c, b→d versus a→d, b→c. Both observed inventories, even their hashes and lengths, are identical. The correct reader-visible paths differ. No function of those observations can return both correct answers. Deterministically pairing sorted paths is reproducible, not an authorization proof. Union of the previous labels can hide legitimate results; treating absent labels as public exposes restricted ones. A unique digest is not proof either in the presence of new copies, replacements or an omitted prior inventory. Stable identity is useful only when authenticated within the relevant policy domain; it is not itself a grant.

To quantify the limited rename-only scenario, exhaust all binary per-file label assignments and bijective moves for groups of 1–6 indistinguishable byte strings (every previous path disappears; same number of new paths; one principal without staff). Independent toy run in hosted JavaScript, no files or held-out questions, no Zig build. Each row of the model is a logical world; these counts are **not** estimates of real-world probabilities or performance. Compare all-public (path-only carry gives this here), sorted pairing, conservative union, and trusted explicit mapping. A leak is one new path exposed to this principal contrary to ground truth; a miss is one known public path suppressed. The explicit mapping is an oracle, not inferred by the algorithm.

| Files/group | Worlds | Mixed policies | Open: leaked paths | Sorted pair: leaks / misses | Union: leaks / misses |
|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 0 | 1 | 0 / 0 | 0 / 0 |
| 2 | 8 | 4 | 8 | 2 / 2 | 0 / 4 |
| 3 | 48 | 36 | 72 | 24 / 24 | 0 / 54 |
| 4 | 384 | 336 | 768 | 288 / 288 | 0 / 672 |
| 5 | 3,840 | 3,600 | 9,600 | 3,840 / 3,840 | 0 / 9,000 |
| 6 | 46,080 | 44,640 | 138,240 | 57,600 / 57,600 | 0 / 133,920 |
| **Total** | **50,362** | **48,616** | **148,689** | **61,754 / 61,754** | **0 / 143,650** |

Sorted pairing got at least one path wrong in 44,450 worlds. Union got at least one path wrong in all 48,616 mixed worlds. Trusted explicit mapping was exact in every world by construction. Uniform policy groups are a special case where either pairing or union is exact **under the closed bijection assumptions only**, not arbitrary folder changes. Denying or refusing ambiguous operations has an availability cost; do not describe that as complete search. These proofs say nothing about the frequency of such moves, engine time or the safety of external identity services.

Reproduce in Node or another JavaScript environment (same enumeration as run; compact output):

```js
function* perms(a) {
  if (!a.length) { yield []; return; }
  for (let i=0; i<a.length; i++)
    for (const p of perms(a.slice(0,i).concat(a.slice(i+1))))
      yield [a[i], ...p];
}
for (let n=1; n<=6; n++) {
  let worlds=0,mixed=0,open=0,leak=0,miss=0,
      uLeak=0,uMiss=0,pairWrong=0,unionWrong=0,explicitWrong=0;
  for (let m=0; m<2**n; m++) {
    const old=Array.from({length:n},(_,i)=>(m>>i)&1);
    const any=old.some(Boolean);
    for (const p of perms(old.map((_,i)=>i))) {
      worlds++;
      mixed+=+(any&&!old.every(Boolean));
      let pw=false,uw=false;
      const truth=p.map(i=>old[i]);
      for (let j=0;j<n;j++) {
        const t=truth[j];
        open+=t;
        if (!old[j]&&t) { leak++; pw=true; }
        if (old[j]&&!t) { miss++; pw=true; }
        if (!any&&t) { uLeak++; uw=true; }
        if (any&&!t) { uMiss++; uw=true; }
        explicitWrong+=+(old[p[j]]!==t);
      }
      pairWrong+=+pw; unionWrong+=+uw;
    }
  }
  console.log({n,worlds,mixed,open,leak,miss,uLeak,uMiss,
               pairWrong,unionWrong,explicitWrong});
}
```

## Prior work and the smaller design

- [Google Zanzibar, USENIX ATC 2019](https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/), abstract: authorization decisions are consistent with causal changes to rights and content. The relevant principle is binding permissions to the authoritative content transition. Not a recommendation to implement Zanzibar or a new distributed dependency.
- [Elastic document and field security](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level), official documentation: access-restricted roles should not write to the same indices. Separate the intended write authority from the reader filter.
- [Elastic connector release notes](https://www.elastic.co/docs/reference/search-connectors/release-notes), official documentation: connector document identity and effective permission intersection have required corrections in practice. Do not confuse a crawl's content discovery with authoritative permissions. Read these primary pages' search excerpts, not the full paper; no claim of algorithmic novelty.

Recommendation for the maintainer, not a new format decision:

1. A plain folder explicitly declared as unmanaged by Simpli labels keeps today's simple local path (no model or permission service). A host-managed policy domain must not silently permit a folder walk to grant access. Prefer a separate host-managed root with one trusted writer of label decisions. Make the distinction durable or enforce it from trusted host configuration on **every** write door, including after deletion of the last restricted record and explicit rebuild. Inferring this mode solely from current nonempty labels fails after their removal. The existing reserved legacy root and root declarations need consideration; do not invent a flag in code yet.
2. Treat content discovery, explicit label assignment (including an explicit empty set), and missing/unknown authorization as distinct states. A walk can report bytes, inventory and inability to read, but cannot grant a new policy. An unchanged or changed known key must keep its established label unless an authoritative operation changes it. If identity is uncertain, the domain's stated policy must decide whether it is the same object; do not infer that from content equality. Preserve ordinary batch semantics only for an authorized writer, not for a caller that lacks the authority to relabel. A policy whose labels are explicitly by path needs a documented rule for renames and replacements.
3. For a mixed folder with object-level labels, prefer refusal of untrusted structural changes over guessing. If choosing a partial repair, quarantine unknown files from **all** retrieval and metadata/count/statistics paths, report scoped incomplete coverage, and allow the host to submit authoritative identity and rights. Old material must not masquerade as current evidence. Whole-index rebuild must be explicit and must not silently downgrade managed roots. A trusted host's explicit move with current generation and labels is the simple alternative; hash-based inference can remain for content work, never as the sole rights authority.
4. Bind resulting content and effective policy to one commit. No extra expensive per-posting operation is required if the writer materializes the correct labels before publication; query-local eligibility memo proposals still work only within one immutable, authorized snapshot. The writer fence and existing generation guard are relevant. Revocation/pinned-generation behavior is a separate existing decision, not solved by this proof.

A simpler near-term rule is to reject ambiguous mixed-authority walks entirely. It may block some existing clients; an explicit separate root/migration workflow is a compatibility decision, not a hidden behavior change. A persistent label policy may require configuration or a layout change; investigate the simplest enforceable option before deciding. The ordinary unlabelled phone should not pay for a new index, identity database or network round trip.

## Next task and success criteria

Before the irreversible incremental-format step, ask the implementing agent to reproduce the *rename after the proposed VQ-465(b) fix* (first as a test of the candidate design). In invented folders, check labelled and unlabelled queries before and after:

- unchanged, changed, removed and re-added same path, rename to fresh path, two identical bytes with different labels and swapped/renamed paths, copies, move over occupied destination, source absent vs denied, rename across roots, unknown old state, other host roots, and last protected file removed then reappearing under a new path;
- explicit authoritative grant/revoke, explicit move, late or stale generation, no-op and refused batch; ordinary folder on an index with no managed rights; whole rebuild and directory with orphan traces;
- all applicable CLI/C/RPC/MCP write doors; query, list, status, snippets/read-back/citations, lexical/expansion counts and hybrid where supported. Compare the newly committed generation with authoritative expected scope, not just returned hit count. Check refusal leaves the prior generation unchanged and a partially authorized reconstruction cannot be reported complete. Include independent fresh reopen and policy/identity faults. Do not treat denied filesystem bytes as verified lack of a document.

Hard gate: **zero unauthorized evidence/metadata exposed**, zero silent loss of authorized evidence relative to declared complete coverage, zero silent grant through an omission or ambiguous rename, zero unintended changes to other roots. Compare correctly completed ordinary-folder updates, time, peak memory and written bytes on existing invented 100 MB/1 GB fixtures within existing permissions; do not add storage or CPU to unlabelled search without a measured need. Refusals, unknown coverage and unavailable results must be separately counted. Only after the correctness gate measure incremental performance. No changed storage format, production behavior, security decision or fresh sealed trial is approved here.

## Scope and limits

Reviewed latest PROJECT-STATE, S8-T85 report and PR46 answer, VQ-464/465, relevant source ranges and indexing docs; founding vision and expanded vision unchanged in the 15-commit comparison since the morning review, research agenda/register reviewed for overlap. No engine run, actual permissions service, OS ACL or crash experiment, timing, laptop load or sealed data in this probe. The run concerns identical-byte rename ambiguity alone. Recommend settling ownership and label lifecycle now, not introducing a broader permissions system or replacing the incremental design.
